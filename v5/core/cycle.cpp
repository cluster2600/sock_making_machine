#include "cycle.hpp"

#include <algorithm>
#include <stdexcept>
#include <vector>

namespace nissen {
namespace {

using Text = std::string_view;

// Independent 84/42 recipe. The CSV is used only by the test executable.
std::vector<Request> recipe() {
    std::vector<Request> plan;
    auto expect = [&](Text chapter, Text check, int slot = 0, int other = 0,
                      Text detail = {}, int sample = 0, int samples = 0) -> Request& {
        plan.push_back({static_cast<int>(plan.size()) + 1, chapter, check,
                        slot, other, detail, sample, samples});
        return plan.back();
    };
    auto batch = [&](Text chapter, Text check, int first) {
        auto& request = expect(chapter, check, first, 84);
        for (int n = first; n <= 84; ++n) request.batch.set(n - 1);
    };
    auto knit = [&](Text chapter, int rounds) {
        for (int i = 0; i < rounds; ++i)
            for (int j = 1; j <= 5; ++j)
                expect(chapter, "cam_clear", 0, 0, "round", j, 5);
    };
    auto transfer = [&](Text chapter, int first, int step, Text direction) {
        for (int n = first; n <= 84; n += step) {
            if (chapter == "widen" && n % 6 == 1) continue;
            for (Text check : {"align", "shuttle_holds", "receiver_holds", "tool_clear"})
                expect(chapter, check, n, 0, direction);
        }
    };
    auto select = [&](Text chapter, Text from, Text to) {
        expect(chapter, "clamp_cut_park", 0, 0, from);
        expect(chapter, "feed_and_trap", 0, 0, to);
    };
    auto pocket = [&](Text chapter, Text exit, int depth) {
        const bool toe = chapter == "toe";
        int event = 0;
        auto stop = [&](Text action, int slot, int second = 0) {
            expect(chapter, "picker", slot, 0, action);
            if (second) expect(chapter, "picker", second, 0, action);
            // Only the first stop in each direction of shaping gets a close-up.
            // These samples reproduce the reference log, not a motor speed.
            ++event;
            if (event == (toe ? 50 : 54)) return;
            const int count = (event == 1 || event == 2 * depth + 1) ? 8 : 3;
            for (int j = 1; j <= count; ++j)
                expect(chapter, "cam_clear", 0, 0, event % 2 ? "left" : "right", j, count);
        };
        for (int i = 1; i <= depth; ++i) {
            stop("hold", 43 - i);
            stop("hold", i);
        }
        if (toe) {
            stop("return", 13, 30); // two picks at one stop, no intervening pass
            for (int i = 12; i >= 1; --i) {
                stop("return", i);
                if (i > 1) stop("return", 43 - i);
            }
        } else {
            for (int i = depth; i >= 2; --i) {
                stop("return", 43 - i);
                stop("return", i);
            }
            expect(exit, "corner_return", 1);
        }
        expect(exit, "corner_return", 42);
        batch(exit, "return_instep", 43);
    };

    expect("comb", "ready", 0, 0, "threaded+clamped+empty+indexed");
    expect("comb", "comb_at_rim").quantity = 84;
    for (int top : {42, 84})
        for (int n = top; n > top - 42; --n)
            expect("cast", "cast_catch", n, 0, n % 2 ? "D" : "C");
    expect("draw", "drawdown").quantity = 84;
    knit("cuff", 10);
    expect("withdraw", "edge_held").quantity = 84;
    transfer("widen", 1, 2, "D>C");
    knit("leg", 22);
    transfer("clear", 1, 6, "D>C");
    expect("park", "dial_clear");
    batch("park", "hold_instep", 43);
    select("red_heel", "blue", "red");
    pocket("heel", "join", 14);
    expect("index", "feed_lifted", 0, 0, "red");
    transfer("instep", 43, 6, "C>D");
    select("blue_foot", "red", "blue");
    knit("foot", 24);
    transfer("plain", 43, 6, "D>C");
    expect("park", "dial_clear");
    knit("plain_round", 1);
    batch("plain_round", "hold_instep", 43);
    select("red_toe", "blue", "red");
    pocket("toe", "exit", 13);
    expect("pickup", "clear_feeder", 0, 0, "red");
    batch("pickup", "crown_holds", 1);
    expect("lift", "secure_tail_and_cut", 0, 0, "red");
    expect("dock", "dock_index", 1, 84);
    expect("fold", "halves_aligned").quantity = 42;
    for (int n = 1; n <= 42; ++n) {
        expect("link", "pair_present", n, 85 - n);
        expect("link", "stitch_caught", n, 85 - n);
    }
    expect("lock", "lock_trim_and_seam").quantity = 42;
    expect("eject", "release_clear", 1, 84).quantity = 84;
    expect("done", "bin_sensor").quantity = 1;
    return plan;
}

void apply(State& s, const Request& r) {
    auto require = [](bool ok) {
        if (!ok) throw std::logic_error("inconsistent loop state in recipe");
    };
    auto all = [&](char owner) {
        return std::all_of(s.owners.begin(), s.owners.end(),
                           [=](char c) { return c == owner; });
    };
    const auto action = r.check;
    const int i = r.slot - 1;
    if (action == "cast_catch") {
        require(s.owners.at(i) == '-');
        s.owners[i] = r.detail.front();
        ++s.cast;
    } else if (action == "align" || action == "shuttle_holds") {
        require(s.held.none() && s.owners.at(i) == r.detail.front());
        if (action == "shuttle_holds") s.owners[i] = 'T';
    } else if (action == "receiver_holds") {
        require(s.owners.at(i) == 'T');
        s.owners[i] = r.detail.back();
        ++s.moved;
    } else if (action == "cam_clear" && r.sample == r.samples) {
        if (r.detail == "round") ++s.rounds;
        else ++s.passes;
    } else if (action == "clamp_cut_park" || action == "feed_lifted" ||
               action == "clear_feeder" || action == "secure_tail_and_cut") {
        require(s.yarn == r.detail);
    } else if (action == "feed_and_trap") {
        s.yarn = r.detail;
    } else if (action == "hold_instep" || action == "return_instep") {
        bool hold = action == "hold_instep";
        require(all('C') && s.held.count() == (hold ? 0u : 42u));
        for (int n = 42; n < 84; ++n) {
            require(s.held[n] != hold);
            s.held[n] = hold;
        }
    } else if (action == "picker" || action == "corner_return") {
        bool hold = r.detail == "hold";
        require(s.owners.at(i) == 'C' && s.held.test(i) != hold);
        s.held.set(i, hold);
        if (action == "picker") ++s.picks;
    } else if (action == "crown_holds") {
        require(all('C') && s.held.none());
        s.owners.assign(84, 'P');
    } else if (action == "pair_present" || action == "stitch_caught") {
        require(r.slot == s.linked + 1 && r.slot + r.other == 85);
        require(s.owners.at(i) == 'P' && s.owners.at(r.other - 1) == 'P');
        if (action == "stitch_caught") {
            s.owners[i] = s.owners[r.other - 1] = 'S';
            ++s.linked;
        }
    } else if (action == "lock_trim_and_seam" || action == "release_clear") {
        require(all('S') && s.linked == 42);
        if (action == "release_clear") s.owners.assign(84, '-');
    } else if (action == "bin_sensor") {
        require(all('-') && s.held.none() && s.linked == 42);
        s.discharged = true;
    }
    ++s.checks;
}

} // namespace

const Request* Cycle::pending() const {
    static const auto plan = recipe();
    if (stopped_ || state_.discharged) return nullptr;
    return &plan.at(state_.checks);
}

bool Cycle::submit(std::optional<Request> observed) {
    auto expected = pending();
    if (!expected) return false;
    if (!observed || *observed != *expected) {
        stopped_ = true;
        return false;
    }
    apply(state_, *expected);
    return true;
}

} // namespace nissen
