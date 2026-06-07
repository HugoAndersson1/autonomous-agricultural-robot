#ifndef ENCODER_H_
#define ENCODER_H_

#include <avr/io.h>

void setup_interrupt_encoder(void);
uint32_t calc_dist_R(void);
uint32_t calc_dist_L(void);
void send_str_dataflag(void);

#endif