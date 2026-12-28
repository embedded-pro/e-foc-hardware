# What the firmware needs to know: e-foc-g474

The pins are the NUCLEO-G474RE's: `pin-data/pinmap.csv`. The rest differs from v1 as follows. The firmware's preset for
this board is `E-FOC-G474`; its state is that of e-foc commit `a97d17f1`. No board has run it yet: `docs/bringup.md`.

| Topic | v1 with the Nucleo | This board | Firmware |
|---|---|---|---|
| Bus voltage scale | 21.25 | 21.0 (200 kΩ / 10 kΩ) | done |
| Over-voltage trip | 58 V, in software | 54 V through COMP4 (PB0), DAC3 channel 2 and the TIM1 break | done |
| 12 V fault | none | PB12 (TIM1_BKIN), low is a fault (D-029) | done; reported as under-voltage |
| Temperature | none | NTC on PC4, ADC2_IN5. It reads far below the hottest FET (S6). It does not find a loose heatsink (D-064) | done: the current limit falls from 71 °C to zero at 77 °C, then a fault |
| Maximum duty | 95 %, FAN7888 bootstrap | 95 % is safe for the bootstrap (S2); current sampling sets the limit: 70 % at 20 kHz | done |
| UCPD pull-downs | the Nucleo's | PB4 and PB6 are free of USB-C: set `PWR_CR3.UCPD1_DBDIS` | done |
| Status LEDs | green, amber, red | green and red; the amber signal is on TP908 (D-044) | done: green has one pattern for each state |
| External flash | none | 1 MB on SPI1: CS PA4, SCK PA5, MISO PA6, MOSI PA7 | done: staged updates |
| DIN1, DIN2 | none | High is active; open reads low (D-049) | done: enable input and external fault input. DIN1 is in use by default: link J1001 pin 1 to pin 6, or the motor does not start |
| Dead time | 500 ns dead band, 70 ns effective, FAN7888 | the driver adds 200 ns (100 ns to 300 ns, D-036), and the gates about 0.1 µs more: they turn on slower than off (S2) | **open:** 500 ns dead band, no compensation until bring-up measures it |
| Current-sense filter | 106 kHz | 482 kHz on the phases (D-028) | not used: a later sample or a higher duty limit is possible |
| 40 kHz PWM (D-059) | not reached | `controlLoopFrequencyHz` (`Logic.hpp`) sets the PWM and the loop together: 25 µs for each loop. The third phase holds 5.25 µs after the trigger (`sensing-chain.md` §1): duty ≤ 58 % unless two ADCs sample in parallel. CUR_A, CUR_B and CUR_C are each on ADC1 and ADC2 | **open:** 20 kHz only |
| Hall sensors | the same pins | ENC_A and ENC_B are TIM4 channels 1 and 2, but ENC_Z (PD2) is on no TIM4 channel: the timer's Hall mode does not work. Read all three as GPIO, with interrupts on EXTI 6, 7 and 2. DIN1 and DIN2 share EXTI 6 and 7 | **open:** no Hall support; an encoder works |
| DIO3, DIO4 | none | DIN3 and DIN4 (high is active), DOUT3 and DOUT4 (high switches the output on). To read DIN3 or DIN4, set its DOUT low (D-049) | **open:** not used; the outputs stay off |
| Analog inputs | none | AIN1 and AIN2 on ADC2: V = 1.65 V + 0.1 × (AIx+ − AIx−). Sample them after the currents (D-049) | **open:** not used |

**Image size.** Commit `a97d17f1`, preset E-FOC-G474, RelWithDebInfo, GCC 13.2.1: `e_foc.sync_foc_sensored.main` is
337,084 bytes. The application slot is 384 KB and holds 393,152 bytes after its 64-byte descriptor, so 56,068 bytes are
left. The staging slot in the external flash is 384 KB, with a journal of 8 KB after it.
