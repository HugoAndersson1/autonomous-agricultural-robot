#ifndef GYRO_H_
#define GYRO_H_


#include <avr/io.h>

void SPI_Init();
uint16_t get_gyro_data(uint8_t cmd);
uint16_t validate_gyro_data(uint16_t raw_data);



#endif

