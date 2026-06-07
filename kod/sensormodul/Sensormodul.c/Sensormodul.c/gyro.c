#include "gyro.h"
#include <avr/io.h>
#define F_CPU 16000000UL
#include <util/delay.h>

#define SPI_DDR DDRB
#define SS_PIN PB4
#define MOSI_PIN PB5
#define  MISO_PIN PB6
#define SCK_PIN PB7
#define SPI_PORT PORTB


void SPI_Init()
{
	//Sätt SS,MOSI, SOCK som utgångar
	SPI_DDR |= (1 << SS_PIN) | (1 <<MOSI_PIN) | (1 << SCK_PIN);
	//Sätt MISO som ingång
	SPI_DDR &= ~(1 << MISO_PIN);
	//dubbla hast enligt datablad
	SPSR = (1 << SPI2X);
	
	//aktivea SPI enligt datablad
	SPCR =	(1 << SPE)   | // Aktivera SPI 
			(1 << MSTR)  | // Master mode 
			(1 << CPOL)  | // SCLK hög vid vila
			(1 << CPHA)  | // Sampla på trailing edge
			(1 << SPR0);   // Hastighet: F_OSC / 8 
		
		//DORD är 0 stom standard
	
}

uint16_t get_gyro_data(uint8_t cmd)
{
	uint8_t high_byte;
	uint8_t low_byte;
	
	// 1. Starta konverteringen
	SPI_PORT &= ~(1 << SS_PIN);           // NSS låg
	SPDR = cmd;                           // Skicka 0x94
	while(!(SPSR & (1 << SPIF)));
	SPI_PORT |= (1 << SS_PIN);            // NSS hög (viktigt för att starta exekvering)
	
	// 2. Vänta på att konverteringen blir klar
	_delay_us(120);                       // Vänta > 115 us
	
	// 3. Läs ut resultatet med ADCR-kommandot (0x80) [cite: 851]
	SPI_PORT &= ~(1 << SS_PIN);           // NSS låg
	SPDR = 0x80;                          // ADCR (ADC Read) kommando
	while(!(SPSR & (1 << SPIF)));
	
	SPDR = 0x00;                          // Dummy för att klocka ut High Byte
	while(!(SPSR & (1 << SPIF)));
	high_byte = SPDR;
	
	SPDR = 0x00;                          // Dummy för att klocka ut Low Byte
	while(!(SPSR & (1 << SPIF)));
	low_byte = SPDR;

	SPI_PORT |= (1 << SS_PIN);            // NSS hög
	
	uint16_t raw_data = (uint16_t)((high_byte << 8) | low_byte);
	uint16_t sensor_data = validate_gyro_data(raw_data);
	return sensor_data;
	
	
}

uint16_t validate_gyro_data(uint16_t raw_data)
{
	if (raw_data & (1 << 15)) 
	{
		return 0xFFFF; // Om bit 15 hög , förkasta mätdatan
	}
	if (!(raw_data & (1 << 13))) 
	{
		return 0xFFFF; // Konvertering ej klar eller ogiltig
	}
	
	// Extrahera 11-bitars ADC-kod (Bit 1 till 11) 
	// Enligt Table 10 ligger AD10...AD0 i bit 11 ner till 1.
	// LSR till höger ett steg och maska ut svaret
	uint16_t clean_data = (raw_data >> 1) & 0x07FF;
	return clean_data;
}
