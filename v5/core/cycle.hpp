#pragma once

#include <bitset>
#include <optional>
#include <string>
#include <string_view>

namespace nissen {

// One software confirmation. Slots, pairs and sequence numbers are one-based.
// Zero means the field does not apply. A sample is a trace index, never a time.
struct Request {
    int checks;
    std::string_view chapter, check;
    int slot, other;
    std::string_view detail;
    int sample, samples;
    int quantity{}; // counted response, e.g. 42 completed stitches
    std::bitset<84> batch{}; // individually confirmed slots for a group operation
    bool operator==(const Request&) const = default;
};

struct State {
    int checks{}, cast{}, moved{}, rounds{}, picks{}, passes{}, linked{};
    std::string owners = std::string(84, '-');
    std::bitset<84> held;
    std::string_view yarn = "blue";
    bool discharged{};
    bool operator==(const State&) const = default;
};

// Single sock only. A missing, stale or inconsistent observation latches a stop.
// No timing, device interfaces or safety control.
class Cycle {
public:
    const State& state() const { return state_; }
    bool stopped() const { return stopped_; }
    const Request* pending() const;
    bool submit(std::optional<Request> observed);

private:
    State state_;
    bool stopped_{};
};

} // namespace nissen
