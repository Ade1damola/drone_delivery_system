# Urban Drone Delivery System (ROS 2)

This is a beginner ROS 2 integration project that simulates an urban drone delivery system in Lagos. It combines **topics**, **services**, **actions**, **custom interfaces**, **parameters**, **QoS**, and **launch files** into one working system.


## 1. What This Project Does

A ground control station sends a single drone on package deliveries:

1. Before flying, **Ground Control** asks the **Mission Validator** if the address is served/valid and the package isn't too heavy.
2. If valid, it sends the mission to the **Delivery Server**, which flies through 4 phases (**Ascending → En route → Descending → Returning**) over 45 seconds and sends feedback every second.
3. **Ground Control** can cancel the mission at any time, and the **Delivery Server** will automatically abort if battery drops too low.
4. Meanwhile, **Telemetry Publisher** continuously streams the drone's position and battery, and **Flight Monitor** watches that stream and warns on low battery.


## 2. System Architecture (Who Talks to Whom)
![System Architecture](docs/system_architecture.png)

* **5 nodes total.**
* **4 continuous nodes** (`telemetry_publisher`, `mission_validator`, `delivery_server`, `flight_monitor`) start together via one launch command.
* **1 on-demand node** (`ground_control`) is run separately whenever you want to dispatch a mission.

### Which ROS 2 Pattern Is Used Where?

| Pattern | Used For | Why? |
| :--- | :--- | :--- |
| **Topic** (`BEST_EFFORT`) | `/drone/position`, `/drone/battery` | Live data (**position** and **battery**) sent continuously |
| **Service** | `/validate_address` | Ask one question, get one quick answer. Used to check if a **delivery address and weight are allowed**. |
| **Action** | `/deliver_package` | A long task that sends **progress updates** every second and can be **cancelled** halfway through. Used for the **actual drone flight**. |
| **Parameters** | Rates, limits, thresholds, distances | Rules like max weight or battery limits stored in `drone_params.yaml` so you can change them without touching Python code. |

## 3. The 5 Nodes

### i. `telemetry_publisher` (Topic Publisher)

* **Role:** Simulates the drone's onboard sensors.
* **Publishes:** `/drone/position` and `/drone/battery` using Best Effort QoS.
* **Behavior:** Circles near Lagos (`6.5244`, `3.3792`) at \~`120 m` altitude and `12.5 m/s`, advancing heading by `2°` per tick. Battery starts at `100%` and drops `0.05%` per tick (voltage follows charge, `22.2 V` at full).
* **Key Parameters:** `drone_id` (`drone_alpha`), `publish_rate_hz` (`5.0` — changeable at runtime; `<= 0` is refused).

### ii. `flight_monitor` (Topic Subscriber)

* **Role:** Watches live telemetry and alerts on low battery.
* **Subscribes to:** `/drone/position` and `/drone/battery` using **Best Effort** QoS.
* **Behavior:** Logs every position message. Logs battery at **INFO** level normally, or **WARN** level (with estimated range) when charge falls below `battery_warn_pct`.
* **Key Parameter:** `battery_warn_pct` (`30.0`).

### iii. `mission_validator` (Service Server — `/validate_address`)

* **Role:** Pre-flight gatekeeper that answers *"can we fly this?"*
* **Checks (in exact order):**
  1. **Zone check:** Address must contain one of the `serviceable_zones`.
  2. **Payload check:** Weight must be `<= max_payload_kg`.
  3. **Flight time check:** `base_flight_time_sec × priority_multiplier` must be `<= max_flight_time_sec`.
* **Note:** Returns `estimated_flight_time = 0.0` on any failure and always reports the current `max_allowed_payload`. Picks up parameter changes on the very next request.
* **Key Parameters:** `serviceable_zones`, `max_payload_kg` (`5.0`), `base_flight_time_sec` (`180.0`), `express_multiplier` (`0.7`), `emergency_multiplier` (`0.5`), `max_flight_time_sec` (`600.0`).

### iv. `delivery_server` (Action Server — `/deliver_package`)

* **Role:** Executes the 45-second flight mission.
* **Behavior:** Steps through `Ascending (5s) → En route (20s) → Descending (5s) → Returning (15s)`, publishing feedback every second. Uses a **`MultiThreadedExecutor`** and **`ReentrantCallbackGroup`** so cancel requests and runtime parameter changes (`min_battery_pct`, `flight_speed_ms`) are handled immediately instead of getting stuck behind the 1-second loop.
* **Key Parameters:** `total_distance_m` (`3500.0`), `flight_speed_ms` (`12.5`), `min_battery_pct` (`15.0`).

### v. `ground_control` (Service & Action Client)

* **Role:** On-demand mission orchestrator (not in the launch file).
* **Behavior:**
  1. Waits up to `5 s` for `/validate_address`; exits if unavailable.
  2. Logs the mission details and calls `/validate_address`; exits if invalid (no goal is ever sent).
  3. Generates a fresh 8-character `delivery_id` and sends the goal to `/deliver_package` asynchronously using ROS 2 **Futures**.
  4. If `cancel_after_sec > 0`, starts a one-shot timer to request cancellation.
  5. Logs every feedback message, logs the final outcome/notes/duration, and exits cleanly.
* **Key Parameters:** `address`, `payload_kg` (`2.5`), `priority` (`express`), `cancel_after_sec` (`15.0`, set `0.0` to fly the full 45 s).


## 4. 45-Second Flight Profile
![Flight Profile](docs/flight_profile.png)

## 5. Build and Run

### Build the workspace

```bash
cd ~/master_ros2_ws
colcon build --packages-select master_ros2_interface drone_delivery_pkg
source install/setup.bash
```

### Terminal 1 — Launch the 4 drone-side nodes

```bash
source ~/master_ros2_ws/install/setup.bash
ros2 launch drone_delivery_pkg drone_system.launch.py
```

### Terminal 2 — Run `ground_control`

**Default demo run (cancels at 15 s):**

```bash
source ~/master_ros2_ws/install/setup.bash
ros2 run drone_delivery_pkg ground_control --ros-args \
  --params-file "$(ros2 pkg prefix drone_delivery_pkg)/share/drone_delivery_pkg/config/drone_params.yaml"
```

**Full 45 s mission (no cancel):**

```bash
ros2 run drone_delivery_pkg ground_control --ros-args \
  -p cancel_after_sec:=0.0
```

**Test validation failure (unknown zone):**

```bash
ros2 run drone_delivery_pkg ground_control --ros-args \
  -p address:="12 Unknown Street, Unknown Town"
```

**Test battery abort mid-flight (in a 3rd terminal around 20 s into a full run):**

```bash
ros2 param set /delivery_server min_battery_pct 50.0
```
