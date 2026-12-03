/*
 * ============================================================================
 * POLYTECHNIC UNIVERSITY OF THE PHILIPPINES
 * College of Engineering - Department of Computer Engineering
 * CMPE 201 / CMPE 20045: Data Structures and Algorithms
 * Instructor: Engr. Julian Lorico Jr. | Section: BSCPE 2-7
 *
 * CASE STUDY 1 (MACHINE PROBLEM): PUP PARKING GARAGE (STACK - LIFO)
 * Modern C++ (C++17) Menu-Driven OOP Implementation
 * ============================================================================
 */

#include <algorithm>
#include <cctype>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>

constexpr int MAX_CAPACITY = 10;

class ArrayStack {
private:
    std::vector<std::string> data_;
    int capacity_;
    int top_;

public:
    explicit ArrayStack(int capacity = MAX_CAPACITY)
        : data_(static_cast<size_t>(capacity)), capacity_(capacity), top_(-1) {}

    bool isEmpty() const { return top_ == -1; }
    bool isFull() const { return top_ == capacity_ - 1; }
    int size() const { return top_ + 1; }
    int availableSlots() const { return capacity_ - size(); }
    int capacity() const { return capacity_; }

    void clear() {
        for (int i = 0; i <= top_; ++i) {
            data_[static_cast<size_t>(i)].clear();
        }
        top_ = -1;
    }

    void push(const std::string& item) {
        if (isFull()) {
            throw std::overflow_error("Stack Overflow: Garage is full.");
        }
        data_[static_cast<size_t>(++top_)] = item;
    }

    std::string pop() {
        if (isEmpty()) {
            throw std::underflow_error("Stack Underflow: Garage is empty.");
        }
        std::string item = data_[static_cast<size_t>(top_)];
        data_[static_cast<size_t>(top_--)].clear();
        return item;
    }

    const std::string& peek() const {
        if (isEmpty()) {
            throw std::underflow_error("Stack Underflow: Garage is empty.");
        }
        return data_[static_cast<size_t>(top_)];
    }

    std::vector<std::string> snapshotBottomToTop() const {
        return std::vector<std::string>(
            data_.begin(), data_.begin() + static_cast<std::ptrdiff_t>(top_ + 1));
    }
};

struct CarRecord {
    std::string plate;
    int arrivals = 0;
    int departures = 0;
    bool currently_parked = false;
};

std::string normalizePlate(const std::string& raw) {
    std::string out;
    bool prev_space = true;
    for (unsigned char ch : raw) {
        if (std::isspace(ch)) {
            if (!prev_space) {
                out.push_back(' ');
                prev_space = true;
            }
        } else {
            out.push_back(static_cast<char>(std::toupper(ch)));
            prev_space = false;
        }
    }
    if (!out.empty() && out.back() == ' ') {
        out.pop_back();
    }
    return out;
}

class PUPParkingGarage {
private:
    ArrayStack garage_;
    std::unordered_map<std::string, CarRecord> records_;
    std::vector<std::string> insertion_order_;

    CarRecord& getOrCreateRecord(const std::string& plate) {
        auto it = records_.find(plate);
        if (it == records_.end()) {
            insertion_order_.push_back(plate);
            records_[plate] = CarRecord{plate, 0, 0, false};
        }
        return records_[plate];
    }

public:
    explicit PUPParkingGarage(int capacity = MAX_CAPACITY) : garage_(capacity) {}

    void reset() {
        garage_.clear();
        records_.clear();
        insertion_order_.clear();
    }

    void arrive(const std::string& plate) {
        auto it = records_.find(plate);
        if (it != records_.end() && it->second.currently_parked) {
            std::cout << "\n  [!!] REJECTED: Car [" << plate
                      << "] is ALREADY parked inside the garage!\n";
            return;
        }

        if (garage_.isFull()) {
            std::cout << "\n  [!!] THE PARKING GARAGE IS FULL! No empty space available ("
                      << garage_.capacity() << "/" << garage_.capacity() << " cars).\n";
            return;
        }

        garage_.push(plate);
        CarRecord& rec = getOrCreateRecord(plate);
        rec.arrivals++;
        rec.currently_parked = true;

        std::cout << "\n  [OK] ARRIVAL ACCEPTED: Car [" << plate << "] parked at Slot #"
                  << garage_.size() << " (TOP).\n"
                  << "       Car [" << plate << "] Counter -> Arrivals: " << rec.arrivals
                  << " | Departures: " << rec.departures << "\n"
                  << "       Availability     -> " << garage_.availableSlots()
                  << " available slot(s) remaining out of " << garage_.capacity() << ".\n";
    }

    void depart(const std::string& plate) {
        if (garage_.isEmpty()) {
            std::cout << "\n  [!!] THE PARKING GARAGE IS EMPTY! No cars are inside to depart.\n";
            return;
        }

        auto it = records_.find(plate);
        if (it == records_.end() || !it->second.currently_parked) {
            std::cout << "\n  [!!] NOT FOUND: Car [" << plate
                      << "] is NOT currently in the parking garage.\n";
            return;
        }

        ArrayStack temp_stack(garage_.capacity());
        int blockers = 0;

        std::cout << "\n  Maneuver Trace:\n";
        while (!garage_.isEmpty() && garage_.peek() != plate) {
            std::string blocker = garage_.pop();
            CarRecord& b_rec = records_[blocker];
            b_rec.departures++;
            b_rec.currently_parked = false;
            temp_stack.push(blocker);
            blockers++;
            std::cout << "    - POP(Garage)  : Car [" << blocker
                      << "] temporarily exited to give way (Arrivals: " << b_rec.arrivals
                      << ", Departures: " << b_rec.departures << ")\n";
        }

        std::string departed = garage_.pop();
        CarRecord& target_rec = records_[departed];
        target_rec.departures++;
        target_rec.currently_parked = false;
        std::cout << "    - POP(Garage)  : Car [" << departed
                  << "] PERMANENTLY DEPARTED garage (Arrivals: " << target_rec.arrivals
                  << ", Departures: " << target_rec.departures << ")\n";

        while (!temp_stack.isEmpty()) {
            std::string returning = temp_stack.pop();
            garage_.push(returning);
            CarRecord& r_rec = records_[returning];
            r_rec.arrivals++;
            r_rec.currently_parked = true;
            std::cout << "    - PUSH(Garage) : Car [" << returning
                      << "] returned to garage Slot #" << garage_.size()
                      << " (Arrivals: " << r_rec.arrivals
                      << ", Departures: " << r_rec.departures << ")\n";
        }

        std::cout << "\n  [OK] DEPARTURE COMPLETED: Car [" << plate << "] left ("
                  << blockers << " blocking car(s) moved).\n"
                  << "       Availability -> " << garage_.availableSlots()
                  << " available slot(s) remaining out of " << garage_.capacity() << ".\n";
    }

    void printDiagram() const {
        auto cars = garage_.snapshotBottomToTop();
        int occ = static_cast<int>(cars.size());
        int avail = garage_.capacity() - occ;

        std::cout << "\n      SINGLE GATE:  v PUSH (Arrival)   ^ POP (Departure)\n"
                  << "      +------------------------------------------------+\n";
        for (int i = garage_.capacity() - 1; i >= 0; --i) {
            if (i < occ) {
                const std::string& p = cars[static_cast<size_t>(i)];
                const CarRecord& r = records_.at(p);
                std::string tag = (i == occ - 1) ? " <-- TOP" : ((i == 0) ? " <-- BOTTOM" : "");
                std::cout << "      | Slot " << std::setw(2) << (i + 1) << " | "
                          << std::left << std::setw(12) << p << std::right
                          << " (Arrive: " << std::setw(2) << r.arrivals
                          << ", Depart: " << std::setw(2) << r.departures << ") |" << tag << "\n";
            } else {
                std::cout << "      | Slot " << std::setw(2) << (i + 1) << " | "
                          << std::left << std::setw(36) << "[ EMPTY ]" << std::right << " |\n";
            }
            std::cout << "      +------------------------------------------------+\n";
        }
        std::cout << "      Occupancy: " << occ << "/" << garage_.capacity()
                  << " cars  |  Available Slots: " << avail << "/" << garage_.capacity() << "\n";
    }

    void printCountersTable() const {
        if (insertion_order_.empty()) {
            std::cout << "      (No cars have arrived or departed yet.)\n";
            return;
        }
        auto cars = garage_.snapshotBottomToTop();
        std::cout << "\n      +----------------+------------+--------------+----------------------+\n"
                  << "      | PLATE NUMBER   |  ARRIVALS  |  DEPARTURES  | CURRENT STATUS       |\n"
                  << "      +----------------+------------+--------------+----------------------+\n";
        for (const std::string& p : insertion_order_) {
            const CarRecord& r = records_.at(p);
            std::string status = "Departed Garage";
            if (r.currently_parked) {
                auto it = std::find(cars.begin(), cars.end(), p);
                int slot_no = static_cast<int>(std::distance(cars.begin(), it)) + 1;
                status = "Parked (Slot #" + std::to_string(slot_no) + ")";
            }
            std::cout << "      | " << std::left << std::setw(14) << r.plate
                      << " |     " << std::right << std::setw(2) << r.arrivals
                      << "     |      " << std::setw(2) << r.departures
                      << "      | " << std::left << std::setw(20) << status << std::right << " |\n";
        }
        std::cout << "      +----------------+------------+--------------+----------------------+\n";
    }
};

void runInteractiveGarage(PUPParkingGarage& garage) {
    std::cout << "\n==============================================================================\n"
              << "  CASE STUDY 1: PUP PARKING GARAGE (STACK ALGORITHM - LIFO, MAX 10 CARS)\n"
              << "==============================================================================\n";
    garage.printDiagram();

    std::string raw_plate;
    while (true) {
        std::cout << "\n  Enter car plate number (or 'status' / 'reset' / 'menu'): ";
        if (!std::getline(std::cin, raw_plate)) break;
        std::string plate = normalizePlate(raw_plate);

        if (plate == "MENU" || plate == "0") break;
        if (plate == "STATUS") {
            garage.printDiagram();
            garage.printCountersTable();
            continue;
        }
        if (plate == "RESET") {
            garage.reset();
            std::cout << "  [OK] Garage cleared and counters reset.\n";
            garage.printDiagram();
            continue;
        }
        if (plate.empty()) {
            std::cout << "  [!!] Plate number cannot be empty.\n";
            continue;
        }

        std::string act;
        while (true) {
            std::cout << "  Arrival or Departure for [" << plate
                      << "] ('a' = arrival, 'd' = departure, 'c' = cancel): ";
            if (!std::getline(std::cin, act)) return;
            std::string clean_act = normalizePlate(act);
            if (clean_act == "C") {
                std::cout << "  Transaction cancelled.\n";
                break;
            }
            if (clean_act == "A") {
                garage.arrive(plate);
                garage.printDiagram();
                garage.printCountersTable();
                break;
            }
            if (clean_act == "D") {
                garage.depart(plate);
                garage.printDiagram();
                garage.printCountersTable();
                break;
            }
            std::cout << "  [!!] Invalid action. Enter 'a', 'd', or 'c'.\n";
        }
    }
}

void runLectureDemo() {
    PUPParkingGarage demo;
    std::cout << "\n==============================================================================\n"
              << "  LECTURE WALKTHROUGH DEMO (ENGR. LORICO'S C1..C6 -> C3 DEPARTS TRACE)\n"
              << "==============================================================================\n";
    for (int i = 1; i <= 6; ++i) {
        demo.arrive("C" + std::to_string(i));
    }
    demo.printDiagram();
    demo.depart("C3");
    demo.printDiagram();
    demo.printCountersTable();
}

int main() {
    PUPParkingGarage garage;
    std::string choice;

    while (true) {
        std::cout << "\n==============================================================================\n"
                  << "  CMPE 201 DATA STRUCTURES & ALGORITHMS - MACHINE PROBLEM COMPILATION (C++)\n"
                  << "==============================================================================\n"
                  << "  [1] Case Study 1: PUP Parking Garage (Stack - LIFO, 10 Cars)\n"
                  << "  [2] Run Lecture Walkthrough Demo (C1..C6 -> C3 Departs)\n"
                  << "  [3] Card 2 Reference: Queue Definition & FIFO Concept (Case Study 2 Slot)\n"
                  << "  [0] Exit Program\n"
                  << "------------------------------------------------------------------------------\n"
                  << "  Select menu option [0-3]: ";

        if (!std::getline(std::cin, choice)) break;
        std::string c = normalizePlate(choice);
        if (c == "1") {
            runInteractiveGarage(garage);
        } else if (c == "2") {
            runLectureDemo();
        } else if (c == "3") {
            std::cout << "\n  QUEUE (FIFO): An ordered list in which ALL insertions are made at one end\n"
                      << "  called the REAR, and ALL deletions are made at the other end called the\n"
                      << "  FRONT. Also known as FIRST-IN-FIRST-OUT (FIFO) algorithm.\n";
        } else if (c == "0") {
            std::cout << "\n  Exiting program. Goodbye!\n";
            break;
        } else {
            std::cout << "  [!!] Invalid option. Please enter 1, 2, 3, or 0.\n";
        }
    }
    return 0;
}

