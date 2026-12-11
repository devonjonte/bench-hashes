// bt2_2d_router.cpp — Exact Cycle-by-Cycle 2D Planar Surface-Code Lattice-Surgery Router,
// Wire-Crossing Congestion Profiler, & Magic-State Distillation Factory Co-Scheduler.
//
// Models a rotated surface-code 2D tile grid (Litinski 2019 Quantum 3:128; Gidney-Fowler 2019 Quantum 3:135):
//   - Every logical qubit occupies one concrete integer tile (x, y).
//   - Free routing tiles form corridors of width w_ch between qubit rows/columns.
//   - Each tock (= d surface-code cycles):
//       * Pauli X executes in-place (0 routing tiles, Pauli frame).
//       * CX(c,t) requires a vertex-disjoint path of free routing tiles connecting neighbors of c and t.
//       * UNAND(a,b,t) requires a vertex-disjoint Steiner tree of free routing tiles connecting a, b, t.
//       * AND/CCX(a,b,t) requires BOTH a ready |CCZ> magic state from a perimeter factory port M[f]
//         AND a vertex-disjoint Steiner tree of free routing tiles connecting a, b, t, and M[f].
//   - Gates unable to find disjoint routing tiles stall (counted as routing-congestion stalls!);
//     non-Clifford gates lacking a ready |CCZ> stall (counted as factory-starvation stalls!).
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <queue>
#include <random>
#include <sstream>
#include <string>
#include <tuple>
#include <vector>

struct QMeta {
    std::string tag;
    int wid, bid;
};

struct Gate {
    int op; // 0=X, 1=CX, 2=AND, 3=UNAND, 4=CCX
    int q[3];
    int nq;
};

struct Circuit {
    int nq = 0;
    std::string kind;
    std::vector<QMeta> qmeta;
    std::vector<Gate> gates;
};

static Circuit load_netlist(const std::string& path) {
    Circuit c;
    std::ifstream f(path);
    if (!f) { std::cerr << "Cannot open " << path << "\n"; std::exit(2); }
    std::string line;
    int ng = 0;
    while (std::getline(f, line)) {
        if (line.empty()) continue;
        std::istringstream iss(line);
        std::string tok;
        iss >> tok;
        if (tok == "HEADER") {
            iss >> c.nq >> ng >> c.kind;
            c.qmeta.resize(c.nq);
            c.gates.reserve(ng);
        } else if (tok == "Q") {
            int id, wid, bid; std::string tag;
            iss >> id >> tag >> wid >> bid;
            c.qmeta[id] = {tag, wid, bid};
        } else if (tok == "G") {
            Gate g;
            iss >> g.op >> g.q[0] >> g.q[1] >> g.q[2];
            g.nq = (g.op == 0) ? 1 : (g.op == 1 ? 2 : 3);
            c.gates.push_back(g);
        }
    }
    return c;
}

// ---------------- 2D Planar Floorplanners (Fair Optimized Layouts for BOTH Ciphers!) ----------------

struct Layout {
    int W, H;                   // Compute-grid dimensions in surface-code tiles
    std::vector<int> qx, qy;    // Fixed physical (x, y) tile per logical qubit
    std::vector<uint8_t> is_q;  // 1 if tile holds a data/ancilla qubit, 0 if free routing tile
    std::vector<std::pair<int,int>> ports; // Perimeter magic-state buffer port coordinates
    std::string name;
};

// Map logical grid slot (gx, gy) onto 2D surface-code grid with routing channels of width w_ch
// around every block of (bx x by) qubits. With bx=1, by=1, stride = 1 + w_ch (every qubit bordered by routing!).
// With bx=2, by=1 (paired qubit strips, Litinski compact/fast block), stride_x = 2 + w_ch, stride_y = 1 + w_ch!
static Layout pack_slots_to_grid(const std::vector<std::pair<int,int>>& slots, int w_ch, int n_ports,
                                 const std::string& lname, bool pair_x = true) {
    int max_gx = 0, max_gy = 0;
    for (auto [gx, gy] : slots) {
        if (gx > max_gx) max_gx = gx;
        if (gy > max_gy) max_gy = gy;
    }
    // Map slot (gx, gy) to physical tile: leave a w_ch-wide perimeter border for magic-state injection!
    int bx = pair_x ? 2 : 1;
    int sx = bx + w_ch;
    int sy = 1 + w_ch;
    auto map_x = [&](int gx) { return w_ch + (gx / bx) * sx + (gx % bx); };
    auto map_y = [&](int gy) { return w_ch + gy * sy; };

    Layout L;
    L.name = lname;
    L.W = map_x(max_gx) + 1 + w_ch;
    L.H = map_y(max_gy) + 1 + w_ch;
    L.qx.resize(slots.size());
    L.qy.resize(slots.size());
    L.is_q.assign(L.W * L.H, 0);
    for (size_t q = 0; q < slots.size(); q++) {
        int x = map_x(slots[q].first);
        int y = map_y(slots[q].second);
        L.qx[q] = x; L.qy[q] = y;
        L.is_q[y * L.W + x] = 1;
    }
    // Distribute `n_ports` magic-state factory buffer ports evenly around the 4 outer routing edges!
    std::vector<std::pair<int,int>> perim;
    for (int x = 0; x < L.W; x++) perim.push_back({x, 0});
    for (int y = 1; y < L.H - 1; y++) perim.push_back({L.W - 1, y});
    for (int x = L.W - 1; x >= 0; x--) perim.push_back({x, L.H - 1});
    for (int y = L.H - 2; y >= 1; y--) perim.push_back({0, y});
    int P = (int)perim.size();
    for (int i = 0; i < n_ports; i++) {
        int idx = (int)((int64_t)i * P / std::max(1, n_ports));
        L.ports.push_back(perim[idx % P]);
    }
    return L;
}

// Compute total weighted 2D Manhattan wirelength of a slot assignment (for SA optimization!)
static int64_t eval_wirelength(const Circuit& c, const std::vector<std::pair<int,int>>& slots) {
    int64_t tot = 0;
    for (const auto& g : c.gates) {
        if (g.op == 0) continue;
        int minx = slots[g.q[0]].first, maxx = minx;
        int miny = slots[g.q[0]].second, maxy = miny;
        for (int k = 1; k < g.nq; k++) {
            int x = slots[g.q[k]].first, y = slots[g.q[k]].second;
            if (x < minx) minx = x; if (x > maxx) maxx = x;
            if (y < miny) miny = y; if (y > maxy) maxy = y;
        }
        int64_t hp = (maxx - minx) + (maxy - miny);
        tot += (g.op == 2 || g.op == 4) ? (2 * hp) : hp;
    }
    return tot;
}

static Layout build_structured_layout(const Circuit& c, const std::string& style, int w_ch, int n_ports) {
    // Place qubits cleanly into a near-square logical slot rectangle [0..GX-1] x [0..GY-1]
    // preserving natural locality of words / bit-slices / S-boxes!
    std::vector<int> order(c.nq);
    for (int i = 0; i < c.nq; i++) order[i] = i;

    if (c.kind == "BLAKE3f" && style == "linear_word") {
        // Group by (word_type, word_id, bit_id): natural 4x4 word-strip placement
        auto rank_q = [&](int q) {
            const auto& m = c.qmeta[q];
            int grp = (m.tag == "v") ? 0 : (m.tag == "m" ? 1 : (m.tag == "g_anc" || m.tag == "c_anc" || m.tag == "cla_anc" ? 2 : 3));
            return std::make_tuple(grp, m.wid, m.bid, q);
        };
        std::sort(order.begin(), order.end(), [&](int a, int b) { return rank_q(a) < rank_q(b); });
    } else if (c.kind == "BLAKE3f" && style == "bitslice_ring") {
        // Group by FOLDED BIT-SLICE RING: bits i and (31-i) adjacent, all 16 words + ancillae of bit i co-located!
        // Cuts 32-bit rotation (>>>16, >>>12, >>>8, >>>7) Manhattan distance dramatically!
        auto ring_pos = [](int b) {
            int r = b & 31;
            return (r < 16) ? (2 * r) : (2 * (31 - r) + 1);
        };
        auto rank_q = [&](int q) {
            const auto& m = c.qmeta[q];
            int grp = (m.tag == "v") ? 0 : (m.tag == "m" ? 2 : 1);
            return std::make_tuple(ring_pos(m.bid), grp, m.wid & 3, m.wid, q);
        };
        std::sort(order.begin(), order.end(), [&](int a, int b) { return rank_q(a) < rank_q(b); });
    } else if (c.kind == "AES128") {
        // Byte-local 4x4 S-box layout: each of the 16 state bytes + its S-box ancillae + key byte co-located!
        auto rank_q = [&](int q) {
            const auto& m = c.qmeta[q];
            int b_slot = m.wid % 16;
            int col = b_slot / 4, row = b_slot % 4;
            int is_ks = (m.tag == "k" || m.wid >= 16) ? 1 : 0;
            return std::make_tuple(col, row, is_ks, m.tag, m.bid, q);
        };
        std::sort(order.begin(), order.end(), [&](int a, int b) { return rank_q(a) < rank_q(b); });
    }

    int side = (int)std::ceil(std::sqrt((double)c.nq));
    int GX = side, GY = (c.nq + GX - 1) / GX;
    std::vector<std::pair<int,int>> slots(c.nq);
    for (int idx = 0; idx < c.nq; idx++) {
        // Serpentine snake ordering preserves 2D locality across row wraps!
        int r = idx / GX;
        int col = (r & 1) ? (GX - 1 - (idx % GX)) : (idx % GX);
        slots[order[idx]] = {col, r};
    }

    if (style == "sa_opt") {
        // Fast Simulated Annealing over pairwise qubit swaps using exact gate-incident adjacency lists!
        std::vector<std::vector<int>> adj(c.nq);
        for (int gi = 0; gi < (int)c.gates.size(); gi++) {
            const auto& g = c.gates[gi];
            if (g.op == 0) continue;
            for (int k = 0; k < g.nq; k++) adj[g.q[k]].push_back(gi);
        }
        auto gate_hp = [&](int gi) -> int64_t {
            const auto& g = c.gates[gi];
            int minx = slots[g.q[0]].first, maxx = minx;
            int miny = slots[g.q[0]].second, maxy = miny;
            for (int k = 1; k < g.nq; k++) {
                int x = slots[g.q[k]].first, y = slots[g.q[k]].second;
                if (x < minx) minx = x; if (x > maxx) maxx = x;
                if (y < miny) miny = y; if (y > maxy) maxy = y;
            }
            int64_t hp = (maxx - minx) + (maxy - miny);
            return (g.op == 2 || g.op == 4) ? (2 * hp) : hp;
        };
        std::mt19937_64 rng(20261211ULL ^ (uint64_t)c.nq);
        int64_t cur_cost = eval_wirelength(c, slots);
        int steps = 120000;
        double T0 = 40.0, T1 = 0.2;
        std::vector<int> seen(c.gates.size(), 0);
        int stamp = 1;
        for (int it = 0; it < steps; it++) {
            int a = (int)(rng() % c.nq), b = (int)(rng() % c.nq);
            if (a == b) continue;
            stamp++;
            int64_t before = 0, after = 0;
            std::vector<int> touched;
            for (int gi : adj[a]) if (seen[gi] != stamp) { seen[gi] = stamp; touched.push_back(gi); before += gate_hp(gi); }
            for (int gi : adj[b]) if (seen[gi] != stamp) { seen[gi] = stamp; touched.push_back(gi); before += gate_hp(gi); }
            std::swap(slots[a], slots[b]);
            for (int gi : touched) after += gate_hp(gi);
            int64_t delta = after - before;
            double temp = T0 * std::pow(T1 / T0, (double)it / steps);
            if (delta <= 0 || std::uniform_real_distribution<double>(0.0, 1.0)(rng) < std::exp(-(double)delta / temp)) {
                cur_cost += delta;
            } else {
                std::swap(slots[a], slots[b]);
            }
        }
    }
    return pack_slots_to_grid(slots, w_ch, n_ports, style, true);
}

// ---------------- Exact Cycle-by-Cycle Vertex-Disjoint 2D Lattice-Surgery Router ----------------

struct SimResult {
    std::string layout;
    int W, H, area_compute;
    int n_ports, tau_fac;
    int64_t total_tocks;
    int64_t ideal_dag_depth;
    int64_t ideal_t_depth;
    int64_t tocks_with_route_stall;
    int64_t tocks_with_fac_stall;
    int64_t total_route_stall_events;
    int64_t total_fac_stall_events;
    int64_t total_hops;
    int64_t total_gates_routed;
    int64_t ccz_routed;
    double avg_manhattan;
    double avg_hops_per_gate;
    double max_parallel_gates;
    double avg_parallel_gates;
    int64_t hops_involving_msg;
    int64_t gates_involving_msg;
};

static SimResult simulate_2d_routing(const Circuit& c, const Layout& L, int tau_fac, int buf_cap = 2) {
    const int N = (int)c.gates.size();
    const int G = L.W * L.H;
    const int dx4[4] = {1, -1, 0, 0};
    const int dy4[4] = {0, 0, 1, -1};

    std::vector<int> last_on_q(c.nq, -1);
    std::vector<int> indeg(N, 0);
    std::vector<std::vector<int>> succ(N);
    for (int i = 0; i < N; i++) {
        const auto& g = c.gates[i];
        for (int k = 0; k < g.nq; k++) {
            int q = g.q[k];
            if (last_on_q[q] != -1) {
                int p = last_on_q[q];
                if (succ[p].empty() || succ[p].back() != i) {
                    succ[p].push_back(i);
                    indeg[i]++;
                }
            }
            last_on_q[q] = i;
        }
    }

    std::vector<int> rem_depth(N, 1), rem_t(N, 0);
    for (int i = N - 1; i >= 0; i--) {
        int md = 0, mt = 0;
        for (int s : succ[i]) {
            if (rem_depth[s] > md) md = rem_depth[s];
            if (rem_t[s] > mt) mt = rem_t[s];
        }
        int is_nc = (c.gates[i].op == 2 || c.gates[i].op == 4) ? 1 : 0;
        rem_depth[i] = md + (c.gates[i].op == 0 ? 0 : 1);
        rem_t[i] = mt + is_nc;
    }
    int ideal_dag = 0, ideal_td = 0;
    for (int i = 0; i < N; i++) {
        if (rem_depth[i] > ideal_dag) ideal_dag = rem_depth[i];
        if (rem_t[i] > ideal_td) ideal_td = rem_t[i];
    }

    std::vector<uint8_t> touches_msg(N, 0);
    for (int i = 0; i < N; i++) {
        for (int k = 0; k < c.gates[i].nq; k++) {
            if (c.qmeta[c.gates[i].q[k]].tag == "m") { touches_msg[i] = 1; break; }
        }
    }

    int F = (int)L.ports.size();
    std::vector<int> port_buf(F, buf_cap);
    std::vector<int> port_phase(F);
    for (int f = 0; f < F; f++) port_phase[f] = (tau_fac > 0) ? (f * tau_fac / std::max(1, F)) : 0;

    std::vector<int> used_tock(G, -1), vis_stamp(G, 0), parent(G, -1), bfs_q(G), target_stamp(G, 0);
    int cur_vis = 0, cur_tgt = 0;

    std::vector<int> ready;
    ready.reserve(4096);
    for (int i = 0; i < N; i++) if (indeg[i] == 0) ready.push_back(i);

    int64_t tock = 0, executed = 0;
    int64_t tocks_r_stall = 0, tocks_f_stall = 0, ev_r_stall = 0, ev_f_stall = 0;
    int64_t total_hops = 0, total_routed_gates = 0, ccz_cnt = 0;
    int64_t sum_manh = 0, hops_msg = 0, gates_msg = 0;
    int max_par = 0;

    auto try_route_steiner = [&](const std::vector<std::pair<int,int>>& terms,
                                 const std::vector<uint8_t>& is_port_term,
                                 std::vector<int>& out_tiles) -> bool {
        out_tiles.clear();
        int m = (int)terms.size();
        auto [x0, y0] = terms[0];
        auto [x1, y1] = terms[1];
        int seed = -1, best_d = 1000000000;
        if (is_port_term[0]) {
            int idx = y0 * L.W + x0;
            if (used_tock[idx] != tock) seed = idx;
        } else {
            for (int d = 0; d < 4; d++) {
                int nx = x0 + dx4[d], ny = y0 + dy4[d];
                if (nx < 0 || nx >= L.W || ny < 0 || ny >= L.H) continue;
                int idx = ny * L.W + nx;
                if (!L.is_q[idx] && used_tock[idx] != tock) {
                    int dist = std::abs(nx - x1) + std::abs(ny - y1);
                    if (dist < best_d) { best_d = dist; seed = idx; }
                }
            }
        }
        if (seed < 0) return false;
        out_tiles.push_back(seed);

        for (int j = 1; j < m; j++) {
            auto [xj, yj] = terms[j];
            cur_tgt++;
            bool has_tgt = false;
            if (is_port_term[j]) {
                int idx = yj * L.W + xj;
                if (used_tock[idx] != tock) { target_stamp[idx] = cur_tgt; has_tgt = true; }
            } else {
                for (int d = 0; d < 4; d++) {
                    int nx = xj + dx4[d], ny = yj + dy4[d];
                    if (nx < 0 || nx >= L.W || ny < 0 || ny >= L.H) continue;
                    int idx = ny * L.W + nx;
                    if (!L.is_q[idx] && used_tock[idx] != tock) {
                        target_stamp[idx] = cur_tgt; has_tgt = true;
                    }
                }
            }
            if (!has_tgt) return false;
            bool already = false;
            for (int u : out_tiles) if (target_stamp[u] == cur_tgt) { already = true; break; }
            if (already) continue;

            cur_vis++;
            int qh = 0, qt = 0;
            for (int u : out_tiles) { vis_stamp[u] = cur_vis; parent[u] = -1; bfs_q[qt++] = u; }
            int hit = -1;
            while (qh < qt) {
                int u = bfs_q[qh++];
                int ux = u % L.W, uy = u / L.W;
                for (int d = 0; d < 4; d++) {
                    int nx = ux + dx4[d], ny = uy + dy4[d];
                    if (nx < 0 || nx >= L.W || ny < 0 || ny >= L.H) continue;
                    int v = ny * L.W + nx;
                    if (vis_stamp[v] == cur_vis || L.is_q[v] || used_tock[v] == tock) continue;
                    vis_stamp[v] = cur_vis; parent[v] = u;
                    if (target_stamp[v] == cur_tgt) { hit = v; break; }
                    bfs_q[qt++] = v;
                }
                if (hit >= 0) break;
            }
            if (hit < 0) return false;
            for (int cur = hit; cur != -1 && parent[cur] != -1; cur = parent[cur]) out_tiles.push_back(cur);
        }
        return true;
    };

    std::vector<int> next_ready, newly_ready, tree_buf;
    std::vector<std::pair<int,int>> terms;
    std::vector<uint8_t> is_port;
    std::vector<int> q_used_tock(c.nq, -1), port_used_tock(F, -1);

    while (executed < N) {
        bool drained = true;
        while (drained) {
            drained = false; next_ready.clear();
            for (int gi : ready) {
                if (c.gates[gi].op == 0) {
                    executed++; drained = true;
                    for (int s : succ[gi]) if (--indeg[s] == 0) next_ready.push_back(s);
                } else next_ready.push_back(gi);
            }
            ready.swap(next_ready);
        }
        if (executed >= N) break;

        if (tau_fac > 0) {
            for (int f = 0; f < F; f++) {
                if ((tock % tau_fac) == port_phase[f] && port_buf[f] < buf_cap) port_buf[f]++;
            }
        } else {
            for (int f = 0; f < F; f++) port_buf[f] = buf_cap;
        }

        std::sort(ready.begin(), ready.end(), [&](int a, int b) {
            if (rem_t[a] != rem_t[b]) return rem_t[a] > rem_t[b];
            if (rem_depth[a] != rem_depth[b]) return rem_depth[a] > rem_depth[b];
            bool na = (c.gates[a].op == 2 || c.gates[a].op == 4);
            bool nb = (c.gates[b].op == 2 || c.gates[b].op == 4);
            if (na != nb) return na > nb;
            return a < b;
        });

        int routed_this_tock = 0;
        bool had_r_stall = false, had_f_stall = false;
        next_ready.clear(); newly_ready.clear();

        for (int gi : ready) {
            const auto& g = c.gates[gi];
            bool q_busy = false;
            for (int k = 0; k < g.nq; k++) if (q_used_tock[g.q[k]] == tock) { q_busy = true; break; }
            if (q_busy) { next_ready.push_back(gi); continue; }

            bool need_ccz = (g.op == 2 || g.op == 4);
            int chosen_port = -1;
            if (need_ccz) {
                int cx = 0, cy = 0;
                for (int k = 0; k < g.nq; k++) { cx += L.qx[g.q[k]]; cy += L.qy[g.q[k]]; }
                cx /= g.nq; cy /= g.nq;
                int best_d = 1000000000;
                for (int f = 0; f < F; f++) {
                    if (port_buf[f] > 0 && port_used_tock[f] != tock) {
                        int d = std::abs(L.ports[f].first - cx) + std::abs(L.ports[f].second - cy);
                        if (d < best_d) { best_d = d; chosen_port = f; }
                    }
                }
                if (chosen_port < 0) { had_f_stall = true; ev_f_stall++; next_ready.push_back(gi); continue; }
            }

            terms.clear(); is_port.clear();
            int minx = 1000000000, maxx = -1, miny = 1000000000, maxy = -1;
            for (int k = 0; k < g.nq; k++) {
                int x = L.qx[g.q[k]], y = L.qy[g.q[k]];
                terms.push_back({x, y}); is_port.push_back(0);
                if (x < minx) minx = x; if (x > maxx) maxx = x;
                if (y < miny) miny = y; if (y > maxy) maxy = y;
            }
            if (need_ccz) { terms.push_back(L.ports[chosen_port]); is_port.push_back(1); }

            if (try_route_steiner(terms, is_port, tree_buf)) {
                for (int u : tree_buf) used_tock[u] = (int)tock;
                for (int k = 0; k < g.nq; k++) q_used_tock[g.q[k]] = (int)tock;
                if (need_ccz) {
                    port_used_tock[chosen_port] = (int)tock;
                    if (tau_fac > 0) port_buf[chosen_port]--;
                    ccz_cnt++;
                }
                int hops = (int)tree_buf.size();
                total_hops += hops; total_routed_gates++;
                sum_manh += (maxx - minx) + (maxy - miny);
                if (touches_msg[gi]) { hops_msg += hops; gates_msg++; }
                routed_this_tock++; executed++;
                for (int s : succ[gi]) if (--indeg[s] == 0) newly_ready.push_back(s);
            } else {
                had_r_stall = true; ev_r_stall++; next_ready.push_back(gi);
            }
        }
        if (had_r_stall) tocks_r_stall++;
        if (had_f_stall) tocks_f_stall++;
        if (routed_this_tock > max_par) max_par = routed_this_tock;
        for (int s : newly_ready) next_ready.push_back(s);
        ready.swap(next_ready);
        tock++;
    }

    SimResult R;
    R.layout = L.name; R.W = L.W; R.H = L.H; R.area_compute = L.W * L.H;
    R.n_ports = F; R.tau_fac = tau_fac;
    R.total_tocks = tock; R.ideal_dag_depth = ideal_dag; R.ideal_t_depth = ideal_td;
    R.tocks_with_route_stall = tocks_r_stall; R.tocks_with_fac_stall = tocks_f_stall;
    R.total_route_stall_events = ev_r_stall; R.total_fac_stall_events = ev_f_stall;
    R.total_hops = total_hops; R.total_gates_routed = total_routed_gates; R.ccz_routed = ccz_cnt;
    R.avg_manhattan = total_routed_gates ? (double)sum_manh / total_routed_gates : 0.0;
    R.avg_hops_per_gate = total_routed_gates ? (double)total_hops / total_routed_gates : 0.0;
    R.max_parallel_gates = max_par;
    R.avg_parallel_gates = tock ? (double)total_routed_gates / tock : 0.0;
    R.hops_involving_msg = hops_msg; R.gates_involving_msg = gates_msg;
    return R;
}

int main(int argc, char** argv) {
    if (argc < 6) {
        std::cerr << "Usage: " << argv[0] << " <netlist> <layout_style> <w_ch> <n_ports> <tau_fac>\n";
        return 2;
    }
    std::string net_path = argv[1], style = argv[2];
    int w_ch = std::stoi(argv[3]), n_ports = std::stoi(argv[4]), tau_fac = std::stoi(argv[5]);
    Circuit c = load_netlist(net_path);
    Layout L = build_structured_layout(c, style, w_ch, n_ports);
    SimResult R = simulate_2d_routing(c, L, tau_fac);
    std::cout << "{"
              << "\"net\":\"" << net_path << "\",\"kind\":\"" << c.kind << "\","
              << "\"qubits\":" << c.nq << ",\"layout\":\"" << R.layout << "\","
              << "\"w_ch\":" << w_ch << ",\"W\":" << R.W << ",\"H\":" << R.H << ","
              << "\"area_compute\":" << R.area_compute << ",\"n_ports\":" << R.n_ports << ","
              << "\"tau_fac\":" << R.tau_fac << ",\"total_tocks\":" << R.total_tocks << ","
              << "\"ideal_dag_depth\":" << R.ideal_dag_depth << ",\"ideal_t_depth\":" << R.ideal_t_depth << ","
              << "\"tocks_route_stall\":" << R.tocks_with_route_stall << ","
              << "\"tocks_fac_stall\":" << R.tocks_with_fac_stall << ","
              << "\"ev_route_stall\":" << R.total_route_stall_events << ","
              << "\"ev_fac_stall\":" << R.total_fac_stall_events << ","
              << "\"avg_manhattan\":" << R.avg_manhattan << ",\"avg_hops\":" << R.avg_hops_per_gate << ","
              << "\"max_par\":" << R.max_parallel_gates << ",\"avg_par\":" << R.avg_parallel_gates << ","
              << "\"ccz_routed\":" << R.ccz_routed << ","
              << "\"hops_msg\":" << R.hops_involving_msg << ",\"gates_msg\":" << R.gates_involving_msg
              << "}\n";
    return 0;
}
