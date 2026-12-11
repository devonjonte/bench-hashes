// allsat_hull.cpp — Exact Shell-by-Shell Projected AllSAT Hull Enumerator using CaDiCaL
// For each weight shell w = 0..w_max, assumes cap_lit[w] (sum(W) <= w), enumerates all
// distinct assignments on projection variables P (blocking ONLY P), verifies exact weight == w,
// and dumps trails for downstream Z3 coupled-carry & real-cipher verification.
#include "cadical.hpp"
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

struct TrailDump {
    int weight;
    std::vector<uint8_t> bits; // 0/1 over proj_vars
};

int main(int argc, char** argv) {
    if (argc < 3) {
        std::cerr << "Usage: " << argv[0] << " <cnf> <meta> [dump_out] [max_per_shell] [timeout_sec] [dump_max]\n";
        return 2;
    }
    std::string cnf_path = argv[1];
    std::string meta_path = argv[2];
    std::string dump_path = (argc >= 4) ? argv[3] : "";
    uint64_t max_per_shell = (argc >= 5) ? std::stoull(argv[4]) : 50000ULL;
    double timeout_sec = (argc >= 6) ? std::stod(argv[5]) : 120.0;
    uint64_t dump_max = (argc >= 7) ? std::stoull(argv[6]) : 500ULL;

    std::vector<int> proj_vars;
    std::vector<int> weight_vars;
    // cap_lits[w] = literal to ASSUME to enforce sum(weight_vars) <= w (0 means no assumption / unconstrained)
    std::vector<std::pair<int, int>> shells; // (w, assume_lit)

    {
        std::ifstream mf(meta_path);
        if (!mf) {
            std::cerr << "Cannot open meta file: " << meta_path << "\n";
            return 2;
        }
        std::string line;
        while (std::getline(mf, line)) {
            if (line.empty() || line[0] == '#') continue;
            std::istringstream iss(line);
            std::string tag;
            iss >> tag;
            if (tag == "P") {
                int v;
                while (iss >> v) proj_vars.push_back(v);
            } else if (tag == "W") {
                int v;
                while (iss >> v) weight_vars.push_back(v);
            } else if (tag == "S") {
                int w, lit;
                if (iss >> w >> lit) shells.push_back({w, lit});
            }
        }
    }

    CaDiCaL::Solver solver;
    solver.set("quiet", 1);

    int max_var = 0;
    const char* err = solver.read_dimacs(cnf_path.c_str(), max_var, 0);
    if (err) {
        std::cerr << "DIMACS read error: " << err << "\n";
        return 2;
    }
    // CRITICAL FOR INCREMENTAL ALLSAT: freeze all projection, weight, and shell variables
    // so BVE (elim) NEVER eliminates or loses witnesses for any variable we query or block!
    for (int pv : proj_vars) solver.freeze(pv);
    for (int wv : weight_vars) solver.freeze(wv);
    for (auto& [w_t, lit] : shells) {
        if (lit != 0) solver.freeze(std::abs(lit));
    }

    auto t_start = std::chrono::steady_clock::now();
    auto elapsed = [&]() -> double {
        auto now = std::chrono::steady_clock::now();
        return std::chrono::duration<double>(now - t_start).count();
    };

    // Custom CaDiCaL terminator for clean timeout
    struct TimerTerm : public CaDiCaL::Terminator {
        std::chrono::steady_clock::time_point start;
        double limit;
        bool timed_out = false;
        bool terminate() override {
            double dt = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
            if (dt >= limit) { timed_out = true; return true; }
            return false;
        }
    } term;
    term.start = t_start;
    term.limit = timeout_sec;
    solver.connect_terminator(&term);

    std::ofstream dump_f;
    if (!dump_path.empty()) {
        dump_f.open(dump_path);
    }
    uint64_t dumped = 0;

    if (shells.empty()) {
        shells.push_back({-1, 0}); // single unconstrained run
    }

    std::cout << "PROJ_VARS " << proj_vars.size() << " WEIGHT_VARS " << weight_vars.size()
              << " SHELLS " << shells.size() << "\n";

    uint64_t total_trails = 0;
    bool global_timeout = false;

    for (auto [w_target, assume_lit] : shells) {
        if (elapsed() >= timeout_sec) { global_timeout = true; break; }
        uint64_t shell_cnt = 0;
        std::map<int, uint64_t> weight_hist;
        bool exhausted = false;
        bool hit_cap = false;

        while (true) {
            if (shell_cnt >= max_per_shell) { hit_cap = true; break; }
            if (elapsed() >= timeout_sec) { global_timeout = true; break; }
            if (assume_lit != 0) solver.assume(assume_lit);
            int res = solver.solve();
            if (res == 20) {
                exhausted = true;
                break;
            }
            if (res != 10) {
                global_timeout = true;
                break;
            }
            // Extract exact weight
            int w_actual = 0;
            for (int wv : weight_vars) {
                if (solver.val(wv) > 0) w_actual++;
            }
            weight_hist[w_actual]++;
            shell_cnt++;
            total_trails++;

            // Dump trail bits if requested
            if (dump_f.is_open() && dumped < dump_max) {
                dump_f << w_actual << " ";
                for (int pv : proj_vars) {
                    dump_f << (solver.val(pv) > 0 ? '1' : '0');
                }
                dump_f << "\n";
                dumped++;
            }

            // Collect blocking clause BEFORE calling solver.add() (which leaves SATISFIED state!)
            std::vector<int> block;
            block.reserve(proj_vars.size());
            for (int pv : proj_vars) {
                int v = solver.val(pv);
                block.push_back(v > 0 ? -pv : pv);
            }
            for (int lit : block) {
                solver.add(lit);
            }
            solver.add(0);
        }

        std::string status = exhausted ? "EXACT" : (hit_cap ? "CAPPED" : "TIMEOUT");
        std::cout << "SHELL w=" << w_target << " status=" << status << " count=" << shell_cnt
                  << " t=" << elapsed();
        if (!weight_hist.empty()) {
            std::cout << " hist=";
            bool first = true;
            for (auto& [wk, cnt] : weight_hist) {
                if (!first) std::cout << ",";
                std::cout << wk << ":" << cnt;
                first = false;
            }
        }
        std::cout << "\n" << std::flush;

        // If a lower shell was capped or timed out, higher shells would overlap unblocked lower trails!
        if (!exhausted) {
            std::cout << "STOP_REASON " << status << " at w=" << w_target << "\n" << std::flush;
            break;
        }
    }

    std::cout << "DONE total_trails=" << total_trails << " dumped=" << dumped
              << " elapsed=" << elapsed() << " timeout=" << (global_timeout ? 1 : 0) << "\n";
    return 0;
}
