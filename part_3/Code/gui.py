
import asyncio
import threading
import queue
import tkinter as tk
from tkinter import ttk, messagebox

from bleak import BleakClient, BleakScanner


# ==========================================
# BLE CONFIGURATION
# ==========================================

DEVICE_NAME = "UNO_R4_BLE"
CHAR_UUID = "19B10001-E8F2-537E-4F6C-D104768A1214"

DETECTION_DISPLAY_TIME = 2000  # milliseconds


# ==========================================
# BLE BACKGROUND WORKER
# ==========================================

class BLEWorker:

    def __init__(self, event_queue):

        self.event_queue = event_queue
        self.loop = asyncio.new_event_loop()
        self.client = None

        self.thread = threading.Thread(
            target=self.run_loop,
            daemon=True
        )

        self.thread.start()

    def run_loop(self):

        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def submit(self, coroutine):

        return asyncio.run_coroutine_threadsafe(
            coroutine,
            self.loop
        )

    async def connect(self):

        try:

            self.event_queue.put(
                ("log", "Searching for Arduino...")
            )

            device = await BleakScanner.find_device_by_name(
                DEVICE_NAME,
                timeout=15.0
            )

            if device is None:

                self.event_queue.put(
                    ("error", "Arduino not found!")
                )
                return

            self.event_queue.put(
                ("log", f"Found: {device.name}")
            )

            self.client = BleakClient(device)

            await self.client.connect()

            await self.client.start_notify(
                CHAR_UUID,
                self.notification_handler
            )

            self.event_queue.put(
                ("connected", True)
            )

            self.event_queue.put(
                ("log", "BLE connected successfully.")
            )

        except Exception as e:

            self.event_queue.put(
                ("error", str(e))
            )

    async def disconnect(self):

        try:

            if self.client and self.client.is_connected:

                await self.client.stop_notify(CHAR_UUID)
                await self.client.disconnect()

            self.client = None

            self.event_queue.put(
                ("connected", False)
            )

            self.event_queue.put(
                ("log", "Disconnected.")
            )

        except Exception as e:

            self.event_queue.put(
                ("error", str(e))
            )

    async def send_command(self, command):

        try:

            if not self.client or not self.client.is_connected:

                self.event_queue.put(
                    ("error", "Arduino is not connected!")
                )
                return

            await self.client.write_gatt_char(
                CHAR_UUID,
                command.encode("utf-8"),
                response=True
            )

            self.event_queue.put(
                ("sent", command)
            )

        except Exception as e:

            self.event_queue.put(
                ("error", str(e))
            )

    def notification_handler(self, sender, data):

        message = data.decode(
            "utf-8",
            errors="replace"
        ).strip()

        self.event_queue.put(
            ("received", message)
        )


# ==========================================
# MAIN GUI
# ==========================================

class ConveyorGUI:

    def __init__(self, root):

        self.root = root

        self.root.title("UNO R4 Conveyor Controller")
        self.root.geometry("850x800")
        self.root.minsize(750, 650)
        self.root.configure(bg="#151922")

        self.event_queue = queue.Queue()

        self.ble = BLEWorker(self.event_queue)

        self.connected = False

        self.frequency = tk.IntVar(value=1000)

        self.sensor_a = False
        self.sensor_b = False

        # Independent sensor timers
        self.sensor_a_timer = None
        self.sensor_b_timer = None

        self.detection_display_time = DETECTION_DISPLAY_TIME

        self.create_interface()

        self.root.after(100, self.process_events)

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_application
        )

    # ======================================
    # INTERFACE
    # ======================================

    def create_interface(self):

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "TScale",
            background="#151922",
            troughcolor="#303746"
        )

        # HEADER

        header = tk.Frame(
            self.root,
            bg="#202735",
            padx=20,
            pady=15
        )

        header.pack(fill="x")

        tk.Label(
            header,
            text="UNO R4 CONVEYOR CONTROLLER",
            font=("Segoe UI", 19, "bold"),
            bg="#202735",
            fg="white"
        ).pack(side="left")

        self.connection_label = tk.Label(
            header,
            text="DISCONNECTED",
            font=("Segoe UI", 10, "bold"),
            bg="#202735",
            fg="#ff5555"
        )

        self.connection_label.pack(side="right")

        # CONNECTION

        connection_frame = self.create_section(
            "BLUETOOTH CONNECTION"
        )

        self.connect_button = tk.Button(
            connection_frame,
            text="CONNECT TO ARDUINO",
            command=self.connect_ble,
            bg="#2563eb",
            fg="white",
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            padx=20,
            pady=10
        )

        self.connect_button.pack(
            fill="x",
            padx=15,
            pady=10
        )

        # MOTOR CONTROL

        motor_frame = self.create_section(
            "CONVEYOR MOTOR CONTROL"
        )

        button_frame = tk.Frame(
            motor_frame,
            bg="#202735"
        )

        button_frame.pack(
            fill="x",
            padx=15,
            pady=15
        )

        self.create_control_button(
            button_frame,
            "START",
            "#16a34a",
            lambda: self.send("START"),
            0
        )

        self.create_control_button(
            button_frame,
            "STOP",
            "#dc2626",
            lambda: self.send("STOP"),
            1
        )

        self.create_control_button(
            button_frame,
            "CW",
            "#2563eb",
            lambda: self.send("CW"),
            2
        )

        self.create_control_button(
            button_frame,
            "CCW",
            "#7c3aed",
            lambda: self.send("CCW"),
            3
        )

        # FREQUENCY CONTROL

        frequency_frame = self.create_section(
            "BELT SPEED CONTROL"
        )

        self.frequency_label = tk.Label(
            frequency_frame,
            text="1000 Hz",
            font=("Segoe UI", 28, "bold"),
            bg="#202735",
            fg="#38bdf8"
        )

        self.frequency_label.pack(pady=(15, 5))

        tk.Label(
            frequency_frame,
            text="Frequency range: 10 Hz - 5000 Hz",
            font=("Segoe UI", 10),
            bg="#202735",
            fg="#aab4c5"
        ).pack()

        self.frequency_slider = tk.Scale(
            frequency_frame,
            from_=10,
            to=5000,
            resolution=1,
            orient="horizontal",
            variable=self.frequency,
            command=self.update_frequency,
            bg="#202735",
            fg="white",
            troughcolor="#374151",
            activebackground="#38bdf8",
            highlightthickness=0,
            showvalue=False,
            length=650
        )

        self.frequency_slider.pack(
            padx=25,
            fill="x",
            pady=10
        )

        scale_buttons = tk.Frame(
            frequency_frame,
            bg="#202735"
        )

        scale_buttons.pack(pady=5)

        tk.Button(
            scale_buttons,
            text="SEND FREQUENCY",
            command=self.send_frequency,
            bg="#0891b2",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=20,
            pady=9
        ).pack(side="left", padx=5)

        tk.Button(
            scale_buttons,
            text="RESET 1000 Hz",
            command=self.reset_frequency,
            bg="#475569",
            fg="white",
            font=("Segoe UI", 10),
            relief="flat",
            padx=20,
            pady=9
        ).pack(side="left", padx=5)

        # SENSOR STATUS

        sensor_frame = self.create_section(
            "OBJECT DETECTION"
        )

        sensor_container = tk.Frame(
            sensor_frame,
            bg="#202735"
        )

        sensor_container.pack(
            fill="x",
            padx=15,
            pady=15
        )

        self.sensor_a_label = self.create_sensor(
            sensor_container,
            "SENSOR A",
            0
        )

        self.sensor_b_label = self.create_sensor(
            sensor_container,
            "SENSOR B",
            1
        )

        # COMMUNICATION LOG

        log_frame = self.create_section(
            "COMMUNICATION LOG"
        )

        self.log_box = tk.Text(
            log_frame,
            height=8,
            bg="#0f172a",
            fg="#d1d5db",
            font=("Consolas", 10),
            relief="flat",
            state="disabled"
        )

        self.log_box.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=10
        )

    # ======================================
    # SECTION CREATION
    # ======================================

    def create_section(self, title):

        frame = tk.LabelFrame(
            self.root,
            text=title,
            font=("Segoe UI", 10, "bold"),
            bg="#202735",
            fg="#38bdf8",
            padx=10,
            pady=5,
            relief="flat"
        )

        frame.pack(
            fill="x",
            padx=20,
            pady=7
        )

        return frame

    def create_control_button(
        self, parent, text, color, command, column
    ):

        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=color,
            fg="white",
            font=("Segoe UI", 12, "bold"),
            relief="flat",
            pady=14
        )

        button.grid(
            row=0,
            column=column,
            padx=5,
            sticky="ew"
        )

        parent.grid_columnconfigure(
            column,
            weight=1
        )

    def create_sensor(self, parent, name, column):

        frame = tk.Frame(
            parent,
            bg="#303b4d",
            padx=20,
            pady=20
        )

        frame.grid(
            row=0,
            column=column,
            padx=8,
            sticky="ew"
        )

        parent.grid_columnconfigure(
            column,
            weight=1
        )

        tk.Label(
            frame,
            text=name,
            font=("Segoe UI", 13, "bold"),
            bg="#303b4d",
            fg="white"
        ).pack(pady=(0, 10))

        label = tk.Label(
            frame,
            text="WAITING",
            font=("Segoe UI", 17, "bold"),
            bg="#475569",
            fg="white",
            width=20,
            height=2,
            relief="flat"
        )

        label.pack(fill="x")

        return label

    # ======================================
    # GUI COMMANDS
    # ======================================

    def connect_ble(self):

        self.connect_button.config(
            state="disabled",
            text="CONNECTING..."
        )

        self.ble.submit(
            self.ble.connect()
        )

    def send(self, command):

        if not self.connected:

            messagebox.showwarning(
                "BLE",
                "Please connect to Arduino first."
            )

            return

        self.ble.submit(
            self.ble.send_command(command)
        )

    def update_frequency(self, value):

        freq = int(float(value))

        self.frequency_label.config(
            text=f"{freq} Hz"
        )

    def send_frequency(self):

        freq = self.frequency.get()

        self.send(f"FREQ:{freq}")

    def reset_frequency(self):

        self.frequency.set(1000)

        self.update_frequency(1000)

        self.send_frequency()

    # ======================================
    # SENSOR DETECTION
    # ======================================

    def handle_detection(self, message):

        message = message.strip().upper()
        self.add_log(f"DEBUG: Sensor handler received [{message}]")

        # SENSOR A DETECTION

        if "DETECTED:A" in message:

            self.sensor_a = True

            self.sensor_a_label.config(
                text="OBJECT DETECTED",
                bg="#16a34a",
                fg="white"
            )

            # Restart Sensor A timer

            if self.sensor_a_timer is not None:

                self.root.after_cancel(
                    self.sensor_a_timer
                )

            self.sensor_a_timer = self.root.after(
                self.detection_display_time,
                self.reset_sensor_a
            )

            self.add_log(
                "SENSOR A: OBJECT DETECTED"
            )

        # SENSOR B DETECTION

        elif "DETECTED:B" in message:

            self.sensor_b = True

            self.sensor_b_label.config(
                text="OBJECT DETECTED",
                bg="#16a34a",
                fg="white"
            )

            # Restart Sensor B timer

            if self.sensor_b_timer is not None:

                self.root.after_cancel(
                    self.sensor_b_timer
                )

            self.sensor_b_timer = self.root.after(
                self.detection_display_time,
                self.reset_sensor_b
            )

            self.add_log(
                "SENSOR B: OBJECT DETECTED"
            )

        # SENSOR CLEAR NOTIFICATIONS

        elif "CLEAR:A" in message:

            self.add_log(
                "SENSOR A: CLEAR NOTIFICATION RECEIVED"
            )

        elif "CLEAR:B" in message:

            self.add_log(
                "SENSOR B: CLEAR NOTIFICATION RECEIVED"
            )

    # ======================================
    # SENSOR RESET
    # ======================================

    def reset_sensor_a(self):

        self.sensor_a = False

        self.sensor_a_label.config(
            text="WAITING",
            bg="#475569",
            fg="white"
        )

        self.sensor_a_timer = None

    def reset_sensor_b(self):

        self.sensor_b = False

        self.sensor_b_label.config(
            text="WAITING",
            bg="#475569",
            fg="white"
        )

        self.sensor_b_timer = None

    # ======================================
    # EVENT QUEUE
    # ======================================

    def process_events(self):

        while True:

            try:

                event, data = self.event_queue.get_nowait()

            except queue.Empty:

                break

            if event == "connected":

                self.connected = data

                if data:

                    self.connection_label.config(
                        text="CONNECTED",
                        fg="#22c55e"
                    )

                    self.connect_button.config(
                        text="CONNECTED",
                        state="normal",
                        bg="#16a34a"
                    )

                else:

                    self.connection_label.config(
                        text="DISCONNECTED",
                        fg="#ff5555"
                    )

                    self.connect_button.config(
                        text="CONNECT TO ARDUINO",
                        state="normal",
                        bg="#2563eb"
                    )

            elif event == "received":

                self.add_log(
                    f"ARDUINO: {data}"
                )

                self.handle_detection(data)

            elif event == "sent":

                self.add_log(
                    f"PC: {data}"
                )

            elif event == "log":

                self.add_log(data)

            elif event == "error":

                self.add_log(
                    f"ERROR: {data}"
                )

                self.connect_button.config(
                    text="CONNECT TO ARDUINO",
                    state="normal"
                )

        self.root.after(
            100,
            self.process_events
        )

    # ======================================
    # LOGGING
    # ======================================

    def add_log(self, message):

        self.log_box.config(
            state="normal"
        )

        self.log_box.insert(
            "end",
            message + "\n"
        )

        self.log_box.see("end")

        self.log_box.config(
            state="disabled"
        )

    # ======================================
    # APPLICATION CLOSE
    # ======================================

    def close_application(self):

        try:

            future = self.ble.submit(
                self.ble.disconnect()
            )

            future.result(timeout=3)

        except Exception:
            pass

        self.ble.loop.call_soon_threadsafe(
            self.ble.loop.stop
        )

        self.root.destroy()


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    root = tk.Tk()

    app = ConveyorGUI(root)

    root.mainloop()
