
import asyncio
from bleak import BleakClient, BleakScanner

# Arduino BLE device name
DEVICE_NAME = "UNO_R4_BLE"

# Must match Arduino UUIDs
CHAR_UUID = "19B10001-E8F2-537E-4F6C-D104768A1214"


# Receive notifications from Arduino
def notification_handler(sender, data):
    message = data.decode("utf-8", errors="replace")
    print(f"\nArduino: {message}")


async def main():

    print("Searching for Arduino UNO R4 WiFi...")

    device = await BleakScanner.find_device_by_name(
        DEVICE_NAME,
        timeout=15.0
    )

    if device is None:
        print("Arduino not found!")
        return

    print(f"Found: {device.name}")
    print("Connecting...")

    async with BleakClient(device) as client:

        print("Connected successfully!")

        # Subscribe to Arduino notifications
        await client.start_notify(
            CHAR_UUID,
            notification_handler
        )

        print("\nBluetooth communication ready.")
        print("Commands: START, STOP, STATUS")
        print("Type EXIT to disconnect.\n")

        while True:

            message = await asyncio.to_thread(
                input, "PC >> "
            )

            if message.upper() == "EXIT":
                break

            if not message:
                continue

            # Send message to Arduino
            await client.write_gatt_char(
                CHAR_UUID,
                message.encode("utf-8"),
                response=True
            )

            print("Message sent:", message)

        await client.stop_notify(CHAR_UUID)

    print("Disconnected.")


if __name__ == "__main__":
    asyncio.run(main())
