# What the firmware needs to know: e-foc-g474

The pins are the NUCLEO-G474RE's: `pin-data/pinmap.csv`. The rest differs from v1 as follows.

| Topic | v1 with the Nucleo | This board | If the firmware does not change |
|---|---|---|---|
| Bus voltage scale | 21.25 | 21.0 (200 kΩ / 10 kΩ) | reads 1 % high |
| Over-voltage trip | 58 V, in software | 54 V through COMP4 (PB0), DAC3 channel 2 and the TIM1 break | the bus can pass 58 V before the trip; the TVS and the 80 V FETs take the excess |
| Dead time | 500 ns dead band, 70 ns effective, FAN7888 | the driver adds 200 ns (100 ns to 300 ns, D-036), and the gates about 0.1 µs more: they turn on slower than off (S2). Measure again | wrong dead-time compensation |
| Maximum duty | 95 %, FAN7888 bootstrap | 95 % is safe for the bootstrap (S2); current sampling sets the limit: 70 % at 20 kHz | conservative |
| Temperature | none | NTC on PC4, ADC2_IN5 | no over-temperature protection. The NTC reads far below the hottest FET: reduce the current at the limit that S6 gives. It does not find a loose heatsink (D-064) |
| 12 V fault | none | PB12 (TIM1_BKIN), low is a fault: enable the break input, active low (D-029) | a sagging gate supply is not seen |
| Current-sense filter | 106 kHz | 482 kHz on the phases (D-028) | none; a later sample or a higher duty limit becomes possible |
| 40 kHz PWM (D-059) | not reached | `controlLoopFrequencyHz` (`Logic.hpp`) sets the PWM and the loop together: 25 µs for each loop. The third phase holds 5.25 µs after the trigger (`sensing-chain.md` §1): duty ≤ 58 % unless two ADCs sample in parallel. CUR_A, CUR_B and CUR_C are each on ADC1 and ADC2 | keep 20 kHz |
| UCPD pull-downs | the Nucleo's | PB4 and PB6 are free of USB-C: set `PWR_CR3.UCPD1_DBDIS` | an extra 5.1 kΩ load on LED_WARNING and ENC_A |
| Status LEDs | green, amber, red | green and red; the amber signal is on TP908 (D-044) | Idle (no calibration), Calibrating and Ready look the same: a green heartbeat |
| Hall sensors | the same pins | ENC_A and ENC_B are TIM4 channels 1 and 2, but ENC_Z (PD2) is on no TIM4 channel: the timer's Hall mode does not work. Read all three as GPIO, with interrupts on EXTI 6, 7 and 2. DIN1 and DIN2 share EXTI 6 and 7: read them through TIM3 | an encoder works; the STM32 port has no Hall support |
| Digital I/O | none | DIN1 to DIN4 (high is active), DOUT3 and DOUT4 (high switches the output on). To read DIN3 or DIN4, set its DOUT low (D-049) | the I/O does nothing; the outputs stay off |
| Analog inputs | none | AIN1 and AIN2 on ADC2: V = 1.65 V + 0.1 × (AIx+ − AIx−). Sample them after the currents (D-049) | the I/O does nothing |
| External flash | none | 1 MB on SPI1: CS PA4, SCK PA5, MISO PA6, MOSI PA7 | no staged updates |

**Image size.** Commit `05d67d1`, preset NUCLEO-G474RE, RelWithDebInfo, GCC 13.2.1: `e_foc.sync_foc_sensored.main` is
326,016 bytes. The application slot holds 327,616 bytes after its descriptor, so 1,600 bytes are left. The build is linked
standalone, without the bootloader's header. The pack must also fit a 320 KB staging slot with its own header and signature.
