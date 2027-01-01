#include "cycle.hpp"

#include <charconv>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <vector>

namespace {
using namespace nissen;

void require(bool ok, const std::string& error) {
    if (!ok) throw std::runtime_error(error);
}

void fault_test(const Cycle& before, std::optional<Request> observation) {
    Cycle trial = before;
    const auto& saved = before.state();
    require(!trial.submit(observation) && trial.stopped() && !trial.pending() &&
            !trial.submit(*before.pending()) && trial.state() == saved && !saved.discharged,
            "failed to stop before confirmation " + std::to_string(saved.checks + 1));
}

void check_reference(const char* path, const std::vector<State>& states) {
    std::ifstream file(path);
    std::string line;
    require(bool(std::getline(file, line)), "cannot read reference CSV");
    if (line.ends_with('\r')) line.pop_back();
    require(line == "usd_frame,render_frame,film_frame,chapter,action,cast,direction,slot,"
                    "stroke,moved,rounds,picks,passes,fold,linked,lock,owners,checks,discharged",
            "unexpected V4 header");
    int frames = 0, last = 0, changes = 0;
    std::string owners(84, '-');
    while (std::getline(file, line)) {
        if (line.ends_with('\r')) line.pop_back();
        const auto error = "reference mismatch at USD frame " + std::to_string(frames);
        // Only the fixed, unquoted V4 trace format is accepted.
        std::istringstream row(line);
        std::vector<std::string> cols;
        for (std::string value; std::getline(row, value, ',');) cols.push_back(value);
        require(cols.size() == 19, error);
        auto number = [&](int col) {
            int value;
            const auto& field = cols[col];
            const char* end = field.data() + field.size();
            auto [p, ec] = std::from_chars(field.data(), end, value);
            require(ec == std::errc{} && p == end, error);
            return value;
        };
        int checks = number(17);
        require(number(0) == frames && checks >= last && checks > 0 &&
                checks < static_cast<int>(states.size()), error);
        // Some checks share a frame. No ownership change may be skipped.
        for (int i = last + 1; i < checks; ++i)
            require(states[i].owners == owners, error);
        const State& s = states[checks];
        require(s.cast == number(5) && s.moved == number(9) && s.rounds == number(10)
                && s.picks == number(11) && s.passes == number(12) && s.linked == number(14)
                && s.owners == cols[16] && cols[18] == (s.discharged ? "True" : "False"),
                error);
        if (owners != s.owners) ++changes;
        owners = s.owners;
        last = checks;
        ++frames;
    }
    require(file.eof() && frames == 1662 && last == 1136 && changes == 240,
            "incomplete reference trace");
    std::cout << frames << " V4 frames matched, " << changes << " ownership transitions\n";
}

void run(bool csv, const char* reference) {
    Cycle cycle;
    std::vector<State> history;
    if (reference) history.push_back(cycle.state());
    if (csv)
        std::cout << "checks,chapter,check,slot,other,detail,cast,moved,rounds,picks,"
                     "passes,linked,owners,discharged\n";
    while (const Request* r = cycle.pending()) {
        if (reference) {
            fault_test(cycle, std::nullopt);
            Request wrong = *r;
            if (wrong.batch.any()) wrong.batch.reset(56); // one interior loop missing
            else if (wrong.quantity) --wrong.quantity;
            else if (wrong.other) --wrong.other;
            else if (wrong.slot) wrong.slot = wrong.slot % 84 + 1;
            else if (wrong.sample) ++wrong.sample;
            else wrong.check = "invalid";
            fault_test(cycle, wrong);
            Request stale = *r;
            --stale.checks;
            fault_test(cycle, stale);
        }
        // Ideal observations are supplied by this offline harness only.
        require(cycle.submit(*r), "nominal confirmation rejected");
        const auto& s = cycle.state();
        if (reference) history.push_back(s);
        if (csv)
            std::cout << s.checks << ',' << r->chapter << ',' << r->check << ',' << r->slot
                      << ',' << r->other << ',' << r->detail << ',' << s.cast << ',' << s.moved
                      << ',' << s.rounds << ',' << s.picks << ',' << s.passes << ',' << s.linked
                      << ',' << s.owners << ',' << s.discharged << '\n';
    }
    const auto& s = cycle.state();
    require(s.checks == 1136 && s.cast == 84 && s.moved == 56 && s.rounds == 57 &&
            s.picks == 105 && s.passes == 102 && s.linked == 42 && s.discharged &&
            !cycle.stopped() && !cycle.submit(std::nullopt), "incomplete cycle");
    if (reference) {
        check_reference(reference, history);
        std::cout << s.checks << " missing, " << s.checks << " incorrect, " << s.checks
                  << " stale responses latched a stop without advancing\n";
    }
    if (!csv)
        std::cout << "Simulation: " << s.cast << " catches, " << s.moved << " transfers, "
                  << s.rounds << " rounds, " << s.picks << " picks, " << s.passes
                  << " passes, " << s.linked << " toe pairs, 1 discharge\n";
}

} // namespace

int main(int argc, char** argv) try {
    if (argc == 1) run(false, nullptr);
    else if (argc == 2 && std::string_view(argv[1]) == "--csv") run(true, nullptr);
    else if (argc == 3 && std::string_view(argv[1]) == "--test") run(false, argv[2]);
    else throw std::runtime_error("usage: v5-cycle [--csv | --test v4/Nissen-V4.csv]");
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
