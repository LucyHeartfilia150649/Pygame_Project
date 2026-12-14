"""
wrist.py - อ่านค่าจาก micro:bit (ต่อ USB), แปลงเป็นมุมข้อมือ, ให้ทิศทางกับเกม, และบันทึกข้อมูลพัฒนาการเป็น CSV

ติดตั้ง: pip install pyserial
ทดสอบแยกจากเกม: python wrist.py COM7
"""

import csv
import math
import os
import sys
import time
from collections import deque
from datetime import datetime

import serial


class WristController:
    def __init__(
        self,
        port,
        patient_id="P001",
        baud=115200,
        log_dir="../Logs",
        on_deg=20,
        off_deg=10,
        smooth=5,
        invert_roll=False,
        invert_pitch=False,
    ):
        # on_deg/off_deg: เอียงเกิน on_deg จึงเริ่มสั่งเดิน, ต่ำกว่า off_deg จึงหยุด (กันค่ากระพริบ)
        self.patient_id = patient_id
        self.on_deg, self.off_deg = on_deg, off_deg
        self.sign_roll = -1 if invert_roll else 1
        self.sign_pitch = -1 if invert_pitch else 1

        self.ser = None
        try:
            self.ser = serial.Serial(port, baud, timeout=0.05)
            print(f"Connected to {port}")
        except serial.SerialException as e:
            print(f"Failed to connect to {port}: {e}")

        # มุมที่ผ่านการเฉลี่ย (smoothing) และออฟเซ็ตจากการ calibrate
        self._buf = deque(maxlen=smooth)
        self.off_pitch = 0.0
        self.off_roll = 0.0
        self.pitch = 0.0
        self.roll = 0.0

        # ผลลัพธ์ที่เกมใช้
        self.direction = (0, 0)  # (dx, dy)  dx: +1 ขวา/-1 ซ้าย, dy: +1 ลง/-1 ขึ้น
        self._state_x = 0
        self._state_y = 0
        self._attack = False
        self._magic = False

        # สถิติต่อรอบ
        self.t_start = time.time()
        self.max_roll_pos = self.max_roll_neg = 0.0
        self.max_pitch_pos = self.max_pitch_neg = 0.0
        self.activations = 0
        self.active_time = 0.0
        self._last_t = self.t_start

        # ไฟล์ log
        os.makedirs(log_dir, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.summary_path = os.path.join(log_dir, f"{patient_id}_summary.csv")
        self._raw_file = open(
            os.path.join(log_dir, f"{patient_id}_{stamp}_raw.csv"),
            "w",
            newline="",
            encoding="utf-8",
        )
        self._raw = csv.writer(self._raw_file)
        self._raw.writerow(["t_ms", "ax", "ay", "az", "pitch_deg", "roll_deg"])
        self._last_raw_log = 0.0

    # ---------- อ่านข้อมูล ----------
    def update(self):
        """เรียกทุกเฟรม: อ่านทุกบรรทัดที่ค้างในบัฟเฟอร์ (ใช้ค่าล่าสุด)"""
        if not self.ser:
            return
        try:
            while self.ser.in_waiting:
                line = self.ser.readline().decode("utf-8", "ignore").strip()
                self._parse(line)
        except (serial.SerialException, OSError):
            print("Serial connection lost")
            self.ser = None

    def _parse(self, line):
        if line == "SPACE":
            self._attack = True
            return
        if line == "CTRL":
            self._magic = True
            return
        parts = line.split(",")
        if len(parts) != 3:
            return
        try:
            ax, ay, az = (int(p) for p in parts)
        except ValueError:
            return
        self._on_sample(ax, ay, az)

    def _raw_angles(self, ax, ay, az):
        pitch = math.degrees(math.atan2(ay, math.hypot(ax, az)))
        roll = math.degrees(math.atan2(ax, math.hypot(ay, az)))
        return pitch, roll

    def _on_sample(self, ax, ay, az):
        self._buf.append(self._raw_angles(ax, ay, az))
        n = len(self._buf)
        raw_p = sum(p for p, _ in self._buf) / n
        raw_r = sum(r for _, r in self._buf) / n
        self.raw_pitch, self.raw_roll = raw_p, raw_r

        self.pitch = (raw_p - self.off_pitch) * self.sign_pitch
        self.roll = (raw_r - self.off_roll) * self.sign_roll

        prev_active = self._state_x != 0 or self._state_y != 0
        self._state_x = self._hyst(self._state_x, self.roll)
        self._state_y = self._hyst(self._state_y, self.pitch)
        self.direction = (self._state_x, self._state_y)
        now_active = self._state_x != 0 or self._state_y != 0

        # สถิติ
        t = time.time()
        if now_active:
            self.active_time += t - self._last_t
            if not prev_active:
                self.activations += 1
        self._last_t = t
        self.max_roll_pos = max(self.max_roll_pos, self.roll)
        self.max_roll_neg = min(self.max_roll_neg, self.roll)
        self.max_pitch_pos = max(self.max_pitch_pos, self.pitch)
        self.max_pitch_neg = min(self.max_pitch_neg, self.pitch)

        # log ดิบประมาณ 20 ครั้ง/วินาที
        if t - self._last_raw_log >= 0.05:
            self._last_raw_log = t
            self._raw.writerow(
                [
                    int((t - self.t_start) * 1000),
                    ax,
                    ay,
                    az,
                    round(self.pitch, 1),
                    round(self.roll, 1),
                ]
            )

    def _hyst(self, state, angle):
        if state == 0:
            if angle > self.on_deg:
                return 1
            if angle < -self.on_deg:
                return -1
        elif state == 1 and angle < self.off_deg:
            return 0
        elif state == -1 and angle > -self.off_deg:
            return 0
        return state

    # ---------- ปุ่ม ----------
    def take_attack(self):
        v, self._attack = self._attack, False
        return v

    def take_magic(self):
        v, self._magic = self._magic, False
        return v

    # ---------- calibrate ----------
    def calibrate(self, seconds=2.0):
        """ให้ผู้ป่วยวางข้อมือในท่าปกติ แล้วใช้ค่าเฉลี่ยเป็นศูนย์ (blocking)"""
        print("Calibrating... keep wrist still")
        ps, rs = [], []
        end = time.time() + seconds
        while time.time() < end:
            self.update()
            if len(self._buf) == self._buf.maxlen:
                ps.append(self.raw_pitch)
                rs.append(self.raw_roll)
            time.sleep(0.02)
        if ps:
            self.off_pitch = sum(ps) / len(ps)
            self.off_roll = sum(rs) / len(rs)
            print(f"Calibrated: pitch0={self.off_pitch:.1f}, roll0={self.off_roll:.1f}")
        else:
            print("Calibration failed: no data")
        self._reset_stats()

    def _reset_stats(self):
        self.t_start = self._last_t = time.time()
        self.max_roll_pos = self.max_roll_neg = 0.0
        self.max_pitch_pos = self.max_pitch_neg = 0.0
        self.activations = 0
        self.active_time = 0.0

    # ---------- ปิดและบันทึกสรุป ----------
    def close(self):
        """เรียกตอนจบรอบ (รวมตอนผู้เล่นตาย/ปิดเกม) เพื่อบันทึกสรุป"""
        duration = time.time() - self.t_start
        new_file = not os.path.exists(self.summary_path)
        with open(self.summary_path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new_file:
                w.writerow(
                    [
                        "date",
                        "duration_s",
                        "max_roll_right",
                        "max_roll_left",
                        "max_pitch_pos",
                        "max_pitch_neg",
                        "activations",
                        "active_time_s",
                    ]
                )
            w.writerow(
                [
                    datetime.now().isoformat(timespec="seconds"),
                    round(duration, 1),
                    round(self.max_roll_pos, 1),
                    round(self.max_roll_neg, 1),
                    round(self.max_pitch_pos, 1),
                    round(self.max_pitch_neg, 1),
                    self.activations,
                    round(self.active_time, 1),
                ]
            )
        self._raw_file.close()
        if self.ser:
            self.ser.close()


if __name__ == "__main__":
    # ทดสอบ: python wrist.py COM7  (กด Ctrl+C เพื่อจบและบันทึกสรุป)
    port = sys.argv[1] if len(sys.argv) > 1 else "COM7"
    wc = WristController(port, log_dir="Logs_test")
    wc.calibrate()
    try:
        while True:
            wc.update()
            print(
                f"pitch={wc.pitch:6.1f}  roll={wc.roll:6.1f}  dir={wc.direction}",
                end="\r",
            )
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        wc.close()
        print("\nSaved.")
