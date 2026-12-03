/*
 * ============================================================================
 * POLYTECHNIC UNIVERSITY OF THE PHILIPPINES
 * College of Engineering - Department of Computer Engineering
 * CMPE 201 / CMPE 20045: Data Structures and Algorithms
 * Instructor: Engr. Julian Lorico Jr. | Section: BSCPE 2-7
 *
 * CASE STUDY 1 (MACHINE PROBLEM): PUP PARKING GARAGE (STACK - LIFO)
 * Standard ANSI C (C99/C11) Menu-Driven Implementation
 * ============================================================================
 */

#include <ctype.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_CAPACITY 10
#define MAX_PLATE_LEN 32
#define MAX_REGISTRY 256

/* Explicit Array-Based Stack ADT matching Engr. Lorico's CLEARSTACK/PUSH/POP */
typedef struct {
    char items[MAX_CAPACITY][MAX_PLATE_LEN];
    int top;
} ArrayStack;

typedef struct {
    char plate[MAX_PLATE_LEN];
    int arrivals;
    int departures;
    bool currently_parked;
} CarRecord;

typedef struct {
    ArrayStack garage_stack;
    CarRecord registry[MAX_REGISTRY];
    int registry_count;
} ParkingGarage;

/* --- Stack ADT Primitives --- */

void CLEARSTACK(ArrayStack *s) {
    s->top = -1;
}

bool EMPTYSTACK(const ArrayStack *s) {
    return s->top == -1;
}

bool FULLSTACK(const ArrayStack *s) {
    return s->top == MAX_CAPACITY - 1;
}

int STACKSIZE(const ArrayStack *s) {
    return s->top + 1;
}

bool PUSH(ArrayStack *s, const char *plate) {
    if (FULLSTACK(s)) {
        return false;
    }
    s->top++;
    strncpy(s->items[s->top], plate, MAX_PLATE_LEN - 1);
    s->items[s->top][MAX_PLATE_LEN - 1] = '\0';
    return true;
}

bool POP(ArrayStack *s, char *out_plate) {
    if (EMPTYSTACK(s)) {
        return false;
    }
    strncpy(out_plate, s->items[s->top], MAX_PLATE_LEN - 1);
    out_plate[MAX_PLATE_LEN - 1] = '\0';
    s->items[s->top][0] = '\0';
    s->top--;
    return true;
}

const char *PEEK(const ArrayStack *s) {
    if (EMPTYSTACK(s)) {
        return NULL;
    }
    return s->items[s->top];
}

/* --- Helper Utilities --- */

void normalize_plate(const char *raw, char *dest) {
    int i = 0, j = 0;
    bool prev_space = true;

    while (raw[i] != '\0' && isspace((unsigned char)raw[i])) {
        i++;
    }
    for (; raw[i] != '\0' && j < MAX_PLATE_LEN - 1; i++) {
        unsigned char ch = (unsigned char)raw[i];
        if (isspace(ch)) {
            if (!prev_space) {
                dest[j++] = ' ';
                prev_space = true;
            }
        } else {
            dest[j++] = (char)toupper(ch);
            prev_space = false;
        }
    }
    if (j > 0 && dest[j - 1] == ' ') {
        j--;
    }
    dest[j] = '\0';
}

bool read_line(char *buf, size_t size) {
    if (fgets(buf, (int)size, stdin) == NULL) {
        return false;
    }
    buf[strcspn(buf, "\r\n")] = '\0';
    return true;
}

void init_garage(ParkingGarage *g) {
    CLEARSTACK(&g->garage_stack);
    g->registry_count = 0;
}

int find_record_index(const ParkingGarage *g, const char *plate) {
    for (int i = 0; i < g->registry_count; i++) {
        if (strcmp(g->registry[i].plate, plate) == 0) {
            return i;
        }
    }
    return -1;
}

CarRecord *get_or_create_record(ParkingGarage *g, const char *plate) {
    int idx = find_record_index(g, plate);
    if (idx >= 0) {
        return &g->registry[idx];
    }
    if (g->registry_count >= MAX_REGISTRY) {
        return NULL;
    }
    CarRecord *rec = &g->registry[g->registry_count++];
    strncpy(rec->plate, plate, MAX_PLATE_LEN - 1);
    rec->plate[MAX_PLATE_LEN - 1] = '\0';
    rec->arrivals = 0;
    rec->departures = 0;
    rec->currently_parked = false;
    return rec;
}

/* --- Display Routines --- */

void display_garage_state(const ParkingGarage *g) {
    int occ = STACKSIZE(&g->garage_stack);
    int avail = MAX_CAPACITY - occ;

    printf("\n      SINGLE GATE:  v PUSH (Arrival)   ^ POP (Departure)\n");
    printf("      +------------------------------------------------+\n");
    for (int i = MAX_CAPACITY - 1; i >= 0; i--) {
        if (i < occ) {
            const char *plate = g->garage_stack.items[i];
            int r_idx = find_record_index(g, plate);
            int arr = (r_idx >= 0) ? g->registry[r_idx].arrivals : 0;
            int dep = (r_idx >= 0) ? g->registry[r_idx].departures : 0;
            const char *tag = (i == occ - 1) ? " <-- TOP" : ((i == 0) ? " <-- BOTTOM" : "");
            printf("      | Slot %2d | %-12s (Arrive: %2d, Depart: %2d) |%s\n",
                   i + 1, plate, arr, dep, tag);
        } else {
            printf("      | Slot %2d | %-36s |\n", i + 1, "[ EMPTY ]");
        }
        printf("      +------------------------------------------------+\n");
    }
    printf("      Occupancy: %d/%d cars  |  Available Slots: %d/%d\n",
           occ, MAX_CAPACITY, avail, MAX_CAPACITY);
}

void display_counters_table(const ParkingGarage *g) {
    if (g->registry_count == 0) {
        printf("      (No cars have arrived or departed yet.)\n");
        return;
    }
    printf("\n      +----------------+------------+--------------+----------------------+\n");
    printf("      | PLATE NUMBER   |  ARRIVALS  |  DEPARTURES  | CURRENT STATUS       |\n");
    printf("      +----------------+------------+--------------+----------------------+\n");
    for (int i = 0; i < g->registry_count; i++) {
        const CarRecord *r = &g->registry[i];
        char status[24] = "Departed Garage";
        if (r->currently_parked) {
            int slot_no = 0;
            for (int s = 0; s <= g->garage_stack.top; s++) {
                if (strcmp(g->garage_stack.items[s], r->plate) == 0) {
                    slot_no = s + 1;
                    break;
                }
            }
            snprintf(status, sizeof(status), "Parked (Slot #%d)", slot_no);
        }
        printf("      | %-14s |     %2d     |      %2d      | %-20s |\n",
               r->plate, r->arrivals, r->departures, status);
    }
    printf("      +----------------+------------+--------------+----------------------+\n");
}

/* --- Core Garage Operations --- */

void process_arrival(ParkingGarage *g, const char *plate) {
    int idx = find_record_index(g, plate);
    if (idx >= 0 && g->registry[idx].currently_parked) {
        printf("\n  [!!] REJECTED: Car [%s] is ALREADY parked inside the garage!\n", plate);
        return;
    }

    if (FULLSTACK(&g->garage_stack)) {
        printf("\n  [!!] THE PARKING GARAGE IS FULL! No empty space available (%d/%d cars).\n",
               MAX_CAPACITY, MAX_CAPACITY);
        return;
    }

    CarRecord *rec = get_or_create_record(g, plate);
    if (rec == NULL) {
        printf("\n  [!!] Registry capacity exceeded.\n");
        return;
    }

    PUSH(&g->garage_stack, plate);
    rec->arrivals++;
    rec->currently_parked = true;

    int occ = STACKSIZE(&g->garage_stack);
    int avail = MAX_CAPACITY - occ;
    printf("\n  [OK] ARRIVAL ACCEPTED: Car [%s] entered Slot #%d (TOP).\n", plate, occ);
    printf("       Car [%s] Counter -> Arrivals: %d | Departures: %d\n",
           plate, rec->arrivals, rec->departures);
    printf("       Availability     -> %d available slot(s) remaining out of %d.\n",
           avail, MAX_CAPACITY);
}

void process_departure(ParkingGarage *g, const char *plate) {
    if (EMPTYSTACK(&g->garage_stack)) {
        printf("\n  [!!] THE PARKING GARAGE IS EMPTY! No cars are inside to depart.\n");
        return;
    }

    int idx = find_record_index(g, plate);
    if (idx < 0 || !g->registry[idx].currently_parked) {
        printf("\n  [!!] NOT FOUND: Car [%s] is NOT currently in the parking garage.\n", plate);
        return;
    }

    ArrayStack temp_stack;
    CLEARSTACK(&temp_stack);
    char buf[MAX_PLATE_LEN];
    int blockers = 0;

    printf("\n  Maneuver Trace:\n");
    /* 1. POP blocking cars onto temp_stack (+1 departure each) */
    while (!EMPTYSTACK(&g->garage_stack) && strcmp(PEEK(&g->garage_stack), plate) != 0) {
        POP(&g->garage_stack, buf);
        int b_idx = find_record_index(g, buf);
        g->registry[b_idx].departures++;
        g->registry[b_idx].currently_parked = false;
        PUSH(&temp_stack, buf);
        blockers++;
        printf("    - POP(Garage)  : Car [%s] temporarily exited to give way (Arrivals: %d, Departures: %d)\n",
               buf, g->registry[b_idx].arrivals, g->registry[b_idx].departures);
    }

    /* 2. POP target car permanently (+1 departure) */
    POP(&g->garage_stack, buf);
    g->registry[idx].departures++;
    g->registry[idx].currently_parked = false;
    printf("    - POP(Garage)  : Car [%s] PERMANENTLY DEPARTED garage (Arrivals: %d, Departures: %d)\n",
           buf, g->registry[idx].arrivals, g->registry[idx].departures);

    /* 3. PUSH blocking cars back from temp_stack (+1 arrival each) */
    while (!EMPTYSTACK(&temp_stack)) {
        POP(&temp_stack, buf);
        PUSH(&g->garage_stack, buf);
        int r_idx = find_record_index(g, buf);
        g->registry[r_idx].arrivals++;
        g->registry[r_idx].currently_parked = true;
        printf("    - PUSH(Garage) : Car [%s] returned to garage Slot #%d (Arrivals: %d, Departures: %d)\n",
               buf, STACKSIZE(&g->garage_stack), g->registry[r_idx].arrivals, g->registry[r_idx].departures);
    }

    int avail = MAX_CAPACITY - STACKSIZE(&g->garage_stack);
    printf("\n  [OK] DEPARTURE COMPLETED: Car [%s] left (%d blocking car(s) moved).\n",
           plate, blockers);
    printf("       Availability -> %d available slot(s) remaining out of %d.\n",
           avail, MAX_CAPACITY);
}

void run_stack_garage_menu(ParkingGarage *g) {
    char raw_input[128];
    char plate[MAX_PLATE_LEN];
    char act_buf[32];

    printf("\n==============================================================================\n");
    printf("  CASE STUDY 1: PUP PARKING GARAGE (STACK ALGORITHM - LIFO, MAX 10 CARS)\n");
    printf("==============================================================================\n");
    display_garage_state(g);

    while (true) {
        printf("\n  Enter car plate number (or 'status' / 'reset' / 'menu'): ");
        if (!read_line(raw_input, sizeof(raw_input))) {
            break;
        }
        normalize_plate(raw_input, plate);

        if (strcmp(plate, "MENU") == 0 || strcmp(plate, "0") == 0) {
            break;
        }
        if (strcmp(plate, "STATUS") == 0) {
            display_garage_state(g);
            display_counters_table(g);
            continue;
        }
        if (strcmp(plate, "RESET") == 0) {
            init_garage(g);
            printf("  [OK] Garage cleared and counters reset.\n");
            display_garage_state(g);
            continue;
        }
        if (plate[0] == '\0') {
            printf("  [!!] Plate number cannot be empty.\n");
            continue;
        }

        while (true) {
            printf("  Arrival or Departure for [%s] ('a' = arrival, 'd' = departure, 'c' = cancel): ", plate);
            if (!read_line(act_buf, sizeof(act_buf))) {
                return;
            }
            char c = (char)tolower((unsigned char)act_buf[0]);
            if (act_buf[0] != '\0' && act_buf[1] == '\0' && (c == 'a' || c == 'd' || c == 'c')) {
                if (c == 'c') {
                    printf("  Transaction cancelled.\n");
                } else if (c == 'a') {
                    process_arrival(g, plate);
                    display_garage_state(g);
                    display_counters_table(g);
                } else {
                    process_departure(g, plate);
                    display_garage_state(g);
                    display_counters_table(g);
                }
                break;
            }
            printf("  [!!] Invalid action. Enter 'a' for arrival, 'd' for departure, or 'c' to cancel.\n");
        }
    }
}

void run_lecture_demo(void) {
    ParkingGarage demo;
    init_garage(&demo);
    const char *init_cars[] = {"C1", "C2", "C3", "C4", "C5", "C6"};

    printf("\n==============================================================================\n");
    printf("  LECTURE WALKTHROUGH DEMO (ENGR. LORICO'S C1..C6 -> C3 DEPARTS TRACE)\n");
    printf("==============================================================================\n");
    for (int i = 0; i < 6; i++) {
        process_arrival(&demo, init_cars[i]);
    }
    display_garage_state(&demo);
    process_departure(&demo, "C3");
    display_garage_state(&demo);
    display_counters_table(&demo);
}

int main(void) {
    ParkingGarage garage;
    init_garage(&garage);
    char choice[32];

    while (true) {
        printf("\n==============================================================================\n");
        printf("  CMPE 201 DATA STRUCTURES & ALGORITHMS - MACHINE PROBLEM COMPILATION (C)\n");
        printf("==============================================================================\n");
        printf("  [1] Case Study 1: PUP Parking Garage (Stack - LIFO, 10 Cars)\n");
        printf("  [2] Run Lecture Walkthrough Demo (C1..C6 -> C3 Departs)\n");
        printf("  [3] Card 2 Reference: Queue Definition & FIFO Concept (Case Study 2 Slot)\n");
        printf("  [0] Exit Program\n");
        printf("------------------------------------------------------------------------------\n");
        printf("  Select menu option [0-3]: ");

        if (!read_line(choice, sizeof(choice))) {
            break;
        }
        if (strcmp(choice, "1") == 0) {
            run_stack_garage_menu(&garage);
        } else if (strcmp(choice, "2") == 0) {
            run_lecture_demo();
        } else if (strcmp(choice, "3") == 0) {
            printf("\n  QUEUE (FIFO): An ordered list in which ALL insertions are made at one end\n");
            printf("  called the REAR, and ALL deletions are made at the other end called the\n");
            printf("  FRONT. Also known as FIRST-IN-FIRST-OUT (FIFO) algorithm.\n");
        } else if (strcmp(choice, "0") == 0) {
            printf("\n  Exiting program. Goodbye!\n");
            break;
        } else {
            printf("  [!!] Invalid option. Please enter 1, 2, 3, or 0.\n");
        }
    }
    return 0;
}

