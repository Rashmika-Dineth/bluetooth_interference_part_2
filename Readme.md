# Part 2 – Separating Bluetooth Communication and Step Pulse Generation Using Dual-Processor Architecture

## Problem Investigation

- Following the previous investigation, it was identified that running Bluetooth communication and step pulse generation within the same Arduino loop() was causing significant timing delays and inconsistencies.

The Arduino UNO R4 WiFi contains two separate processors:

    - Renesas RA4M1: The main microcontroller responsible for executing the Arduino sketch and controlling GPIO operations.

    - ESP32-S3: The onboard wireless processor responsible for Wi-Fi and Bluetooth connectivity. By default, it also provides USB-to-serial bridge functionality and supports communication with the main microcontroller.

- Based on this architecture, a new approach was proposed to separate Bluetooth communication from real-time step pulse generation.

- The objective was to use the ESP32-S3 for Bluetooth communication while utilising the Renesas RA4M1's hardware timer capabilities to generate accurate step pulses for the TB6600 stepper motor driver.

## Identified Solution

- During further investigation, I explored whether both processors could be utilised independently for their respective tasks without requiring extensive firmware modifications.

- Initially, I investigated the possibility of independently programming the ESP32-S3 and Renesas RA4M1. However, further research into the Arduino UNO R4 WiFi architecture revealed that overwriting the ESP32-S3 firmware would disrupt its default communication and USB-serial bridge functionality.
[Programming the ESP32 (Advanced)](https://docs.arduino.cc/tutorials/uno-r4-wifi/cheat-sheet)


<table>
  <tr>
    <td>
      <img src="./images/3.JPG" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
    <td>
      <img src="./images/4.JPG" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
  </tr>
</table>

Source :[Arduino Docs UNO R4 WiFi](https://docs.arduino.cc/tutorials/uno-r4-wifi/cheat-sheet)

- Therefore, instead of reprogramming both processors, I investigated the hardware timer capabilities available within the Renesas RA4M1 microcontroller.

The Renesas RA4M1 includes a General PWM Timer (GPT) peripheral, which can generate hardware-controlled pulse signals without relying on continuous software execution inside the main loop().

[RA FSP Documentation](https://renesas.github.io/fsp/group___g_p_t.html#ga97d0a9c1a8fb6b88d1c12756dd8ce2d2)

### This approach allows:

- Bluetooth communication to continue through the onboard ESP32-S3.

- Step pulse generation to be handled using the Renesas RA4M1 GPT peripheral.

- Pulse frequency to be dynamically controlled through Bluetooth commands.

- GPIO operations to be controlled wirelessly.

- Bluetooth communication and pulse generation to operate without the timing interference observed in the previous implementation.

## Implementation and Investigation

- After reviewing the Renesas RA4M1 documentation and investigating its available timer peripherals, I successfully implemented GPT-based pulse generation using the Arduino UNO R4 WiFi.

- The implementation retained the standard Arduino UNO R4 WiFi firmware architecture, allowing the onboard Bluetooth functionality to remain operational without separately programming the ESP32-S3.

- The GPT peripheral was configured to generate step pulses, while Bluetooth commands were used to control the pulse frequency and other GPIO operations.

![](./images/5.JPG)

[The arduino code can be found here](./Code/bluetooth_speed_control/bluetooth_speed_control.ino)


### The main objectives of the implementation were:

- Configure the GPT peripheral for hardware-based pulse generation.

- Generate continuous step pulses independently of the Bluetooth communication process.

- Dynamically adjust the pulse frequency through Bluetooth commands.

- Control additional GPIO outputs through Bluetooth.

- Verify pulse timing and frequency using a digital oscilloscope.

- Test the implementation with the modularised conveyor belt system.

## Experimental Results

    - The implementation was successful, and the Arduino UNO R4 WiFi was able to generate approximately 172 kHz step pulse signals using the Renesas RA4M1 GPT peripheral.

    - Bluetooth communication remained operational during pulse generation, and the pulse frequency could be adjusted through wireless commands without the timing interruptions observed in Part 1.


### The following results were obtained:

- Successfully generated approximately 172 kHz pulse signals using the GPT peripheral.

- Successfully controlled pulse frequency through Bluetooth commands.

- Maintained continuous pulse generation while Bluetooth communication was active.

- Successfully controlled additional GPIO operations through Bluetooth.

- Eliminated the significant pulse timing delays observed with the previous software-based pulse generation approach.

### Oscilloscope measurements:

![](./images/scope_15.png)

<table>
  <tr>
    <td>
      <img src="./images/scope_9.png" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
    <td>
      <img src="./images/scope_10.png" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
  </tr>
    <tr>
    <td>
      <img src="./images/scope_11.png" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
    <td>
      <img src="./images/scope_12.png" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
  </tr>
    <tr>
    <td>
      <img src="./images/scope_13.png" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
    <td>
      <img src="./images/scope_14.png" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
  </tr>
</table>

### Modularised Conveyor Belt Integration

 - After successfully verifying the GPT-based pulse generation and Bluetooth communication, the implementation was integrated into the modularised conveyor belt system.

- The system was tested with the TB6600 stepper motor driver and stepper motor to verify its actual operating performance.

#### The results were very successful:

- The conveyor belt operated smoothly while Bluetooth communication was active.

- Motor speed could be adjusted using Bluetooth commands.

- Additional conveyor control functions could be operated wirelessly.

- No significant pulse timing interruptions were observed during the tests.

- The system maintained stable operation while receiving Bluetooth commands.

        This confirmed that the proposed hardware timer-based approach was suitable for the conveyor belt control application.

![](./images/1.jpg)

<table>
    <tr>
    <td>
      <img src="./images/2.jpg" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
    <td>
      <img src="./images/6.jpg" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
  </tr>
    <tr>
    <td>
      <img src="./images/7.jpg" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
    <td>
      <img src="./images/8.jpg" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
  </tr>
</table>

## Conclusion

- The second investigation successfully addressed the pulse timing problems identified in Part 1.

- Instead of generating step pulses through continuous software execution, the Renesas RA4M1 GPT peripheral was utilised to generate hardware-controlled pulse signals. At the same time, the onboard ESP32-S3 continued handling Bluetooth communication.

- The experimental results demonstrated that the Arduino UNO R4 WiFi could generate approximately 172 kHz pulse signals while maintaining Bluetooth communication and allowing dynamic frequency and GPIO control.

- The implementation was subsequently tested with the modularised conveyor belt system, where it demonstrated successful wireless control and stable motor operation.

        Overall conclusion: Separating time-critical pulse generation from the software execution flow using the Renesas RA4M1 GPT peripheral provided a successful solution to the Bluetooth-related timing problem. The approach also demonstrated that the Arduino UNO R4 WiFi's dual-processor architecture and hardware timer capabilities can be effectively utilised for wireless control applications requiring high-frequency step pulse generation.

<table>
  <tr>
    <td>
      <img src="./part_3/Images/Image_9.jpg" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
    <td>
      <img src="./part_3/Images/Image_10.jpg" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
  </tr>
  <tr>
    <td>
      <img src="./part_3/Images/Image_11.jpg" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
    <td>
      <img src="./part_3/Images/Image_12.jpg" alt="DOBOT M1 SCARA – Day 1" width="500">
    </td>
  </tr>
</table>

### Application Interface and Source Code

#### Desktop Application GUI

The screenshot below shows the graphical user interface of the developed Windows-based Python application.

  ![](./part_3/Images/3.jpg)

#### Python Source Code

The Python source code used to develop the desktop application is included below for project documentation and future development.

[python gui code](./part_3/Code/gui.py)

#### Arduino Source Code

[Bluetooth arduiono code](./part_3/Code/bluetooth_speed_control/bluetooth_speed_control.ino)

#### Additional Results

The Windows-based Python application was successfully tested, and all implemented functions passed the tests. Bluetooth communication, conveyor control and proximity-sensor data reception worked as expected during testing. This confirms that the desktop application can communicate with the conveyor controller and provide the intended monitoring and control functionality.



