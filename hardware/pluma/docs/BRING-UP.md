# The first five boards

Order `outputs/prototype`. Number the boards 1 to 5 in the white field and write down every measurement. **Stop at the first step that fails.** You need: bench supply with current limit, multimeter, oscilloscope, ST-Link, USB-serial adapter of **3.3 V**, 50 ohm load for U.FL, and a spectrum analyser or a power meter.

Board 1 goes without its radio module until step 4.

1. **Look.** With a magnifier: bridges on the processor, pin 1 of U1 and U3 (white dot), bar of D1 to the left. Tick the band on the underside.
2. **Resistance, no supply.** Between 5V and GND, and between 3V3 (pad on the underside) and GND: more than 100 ohm after a few seconds.
3. **First supply.** 5.0 V, limit 100 mA. Expect less than 60 mA, and 3.25 to 3.35 V on the 3V3 pad. More current, or a hot part: switch off.
   * Turn the polarity round for a second: no current.
4. **Solder the radio** on board 1. Repeat steps 2 and 3. **Fit the 50 ohm load** and leave it on.
5. **Firmware.** Take `arisr-stm32f411-*.hex`, **version 2.4.2 or later**, from the [ARIS releases](https://github.com/aris-radio/firmware-stm32f4xx/releases). Older ones have [known faults](https://github.com/aris-radio/documentation/blob/main/src/status.md).
   * By SWD: 3V3, DIO, CLK, RST and GND on the underside. 3V3 only tells the ST-Link the voltage: power the board from J1.
   * Or by serial: bridge the two BOOT pads, touch the RESET pads for a moment, load with STM32CubeProgrammer over UART, take the bridge off and reset.
   * `ST` flashes twice a second: it works and has no network yet.
6. **Talk.** Adapter to J1: TX to RX, RX to TX, GND. `arisr info` answers with the version 2.4.2 or later, and each board has a different address.
7. **Network.** Lowest power first:
   ```
   arisr keygen
   arisr config --net-a TEST --region EU868 --power 2
   arisr info
   ```
   It must say `radios 1` and `running`. If it says `no radio`: NSS, SCK, MISO, MOSI, RESET, in that order. Cut the power and check that the configuration is still there.
8. **Supply under load.** Oscilloscope on 3V3. Send at 2, 14 and 20 dBm: the dip must stay under 100 mV. Lower the 5 V slowly to 4.0 V: no reset.
9. **Radio.** With the analyser, inside a shielded room or into a cable: power at 2, 14 and 20 dBm, harmonics to 6 GHz, error of frequency. Compare the U.FL with the output pad of a loose module: more than 0.5 dB lost points to the line.
10. **Two boards, one hour**, with antennas and legal power: messages both ways, `failed` at zero.
11. **Heat.** 30 minutes at the highest duty the region allows, in air at 45 C. No part above 85 C.
12. **In a drone, without propellers.** Repeat step 10 with the video link on, then with the motors running. Compare `arisr stats` with the bench. This is the test that decides.
13. **Vibration.** After the first hover, look at both plugs, the crystal and the solder of the module.
14. **Read protection.** On one board, set level 1 (RDP 1, **never 2**) with STM32CubeProgrammer. Then try to read the flash by SWD and by J1 with BT: both must refuse. Without it, the network key can be read through J1. See [ARIS-COMPLIANCE](../ARIS-COMPLIANCE.md).
15. **Power cuts.** Cut the supply 100 times while it sends. The counter must never go back.

Keep one board untouched as a reference. Send the results to ARIS too: nobody has built any of their boards yet.
