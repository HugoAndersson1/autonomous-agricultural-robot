/*
 * Sensormodul.c.c
 *
 * Created: 2026-04-08 09:04:45
 * Author : hugan383
 */ 

#include <avr/io.h>
#include <stdbool.h>
#include <stdlib.h>
#include <avr/interrupt.h>
#define F_CPU 16000000UL
#include <util/delay.h> // Kr�vs f�r _delay_ms()
#include <stdio.h>
#include "encoder.h"
#include "gyro.h"


volatile bool send_data_flag = false;
volatile uint32_t system_ms = 0;


void USART_Init( unsigned int baud )
{
	// Enable double speed
	UCSR0A = (1 << U2X0);
	// Set baud rate 
	UBRR0H = (unsigned char)(baud>>8);
	UBRR0L = (unsigned char)baud;
	// Enable transmitter and reciver
	UCSR0B = (1<<RXEN0)|(1<<TXEN0);
	// 8 data bits, 1 stop bit (8N1)
	UCSR0C = (1 << UCSZ01) | (1 << UCSZ00);
}

/*
void ISR_init_UART()
{
	// UCSR0B �r ju kontrollregistret f�r uart och RXCIE0 �r av och p� f�r interrupt RXCIE0 �r bit 7 ("Recieve Complete Interrupt Enable")
	UCSR0B |= (1 << 7);
	//sei();
}
*/

void USART_Transmit(unsigned char data)
{
	// V�nta tills s�ndbuffert �r tom
	while (!(UCSR0A & (1 << UDRE0)));

	// Skicka data
	UDR0 = data; // skriver till UDRn I/O Registret
}

void send_uart_data_odo(uint32_t data_R,uint32_t data_L)
{
	char buffer[15];
	
	//Skicka Prefix
	USART_Transmit('[');
	
	ltoa(data_R, buffer, 10);
	//konverterar tal till str�ng bas 10 i buffert
	
	//Loopa igenom bufferten och skicka varje tecken tills vi n�r sluttecknet '\0'
	for (int i = 0; buffer[i] != '\0'; i++)
	{
		USART_Transmit(buffer[i]);
	}
	
	//Skicka kommatecken som separerar talen
	USART_Transmit(',');
	ltoa(data_L, buffer, 10);
	
	//Loopa igenom bufferten och skicka varje tecken tills vi n�r sluttecknet '\0'
	for (int i = 0; buffer[i] != '\0'; i++)
	{
		USART_Transmit(buffer[i]);
	}
	
	// 4. Skicka ] s� Pien vet att paketet �r klart
	USART_Transmit(']');
	
}

void send_uart_data_gyro(uint16_t data)
{
	char buffer[15];
	
	//Skicka Prefix
	USART_Transmit('$');
	
	ltoa(data, buffer, 10);
	//konverterar tal till str�ng bas 10 i buffert
	
	//Loopa igenom bufferten och skicka varje tecken tills vi n�r sluttecknet '\0'
	for (int i = 0; buffer[i] != '\0'; i++)
	{
		USART_Transmit(buffer[i]);
	}
	
	// 4. Skicka ] s� Pien vet att paketet �r klart
	USART_Transmit('\n');
}


void send_sensor_data(uint32_t time, uint32_t odo_L, uint32_t odo_R, uint16_t gyro_data)
{
		char buffer[50];
	
		//Skicka Prefix
		USART_Transmit('$');
		
		sprintf(buffer, "$%lu,%lu,%lu,%u\n", time, odo_L, odo_R, gyro_data);
		
		for (int i = 0; buffer[i] != '\0'; i++) {
			USART_Transmit(buffer[i]);
		}
		
		// 4. Skicka ] s� Pien vet att paketet �r klart
		USART_Transmit('\n');
}

void timer1_init() 
{
	// S�tt Timer 1 i CTC-l�ge (Clear Timer on Compare Match)
	TCCR1B |= (1 << WGM12);
	// S�tt prescaler till 256
	TCCR1B |= (1 << CS12);
	// R�kna ut v�rde f�r 10Hz (0.1s): (16MHz / (256 * 10)) - 1 = 6249
	OCR1A = 6249;
	// Aktivera avbrott f�r Compare Match A
	TIMSK1 |= (1 << OCIE1A);
}

ISR(TIMER1_COMPA_vect) 
{
	send_data_flag = true; // S�tt flaggan var 10:e ms
	system_ms += 1; // Om den k�rs vid 10Hz
}

int main(void)
{
	USART_Init(207);
	timer1_init();
	SPI_Init();
    setup_interrupt_encoder(); //aktiverear INT0/INT1 och sei()
	DDRB |= (1 << DDB0); //funkar denna?
	DDRA |= (1 << DDA0); //ta bort dessa sen?
	/* Replace with your application code */
    while (1) 
    {
		if (send_data_flag)
		{
			send_str_dataflag();
			uint32_t curr_dist_R =  calc_dist_R();
			uint32_t curr_dist_L = calc_dist_L();
			uint16_t gyro_data = get_gyro_data(0x94);

			send_sensor_data(system_ms, curr_dist_L, curr_dist_R, gyro_data );
			
			send_data_flag = false;		
		}	
    }
}

