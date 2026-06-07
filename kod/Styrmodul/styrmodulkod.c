/*
 * Styrmodul.c
 *
 * Created: 2026-03-30 13:50:50
 * Author : herka815
 */
#define F_CPU 16000000UL
#include <avr/io.h>
#include <stdbool.h>

#define BAUD 115200
#define BAUD_VALUE ((F_CPU / (8UL * BAUD)) - 1)

void USART_Init(unsigned int baud) {
    // Enable double speed
    UCSR0A = (1 << U2X0);
    /* Set baud rate */
    UBRR0H = (unsigned char)(baud >> 8);
    UBRR0L = (unsigned char)baud;
    /* Enable tansmitter and reciver*/
    UCSR0B = (1 << RXEN0) | (1 << TXEN0);
    // 8 data bits, 1 stop bit (8N1)
    UCSR0C = (1 << UCSZ01) | (1 << UCSZ00);
}

void PORTDPWM_init() {
    // PortD som vi använder till PWM är kopplat till timer1
    DDRD |= (1 << 4) | (1 << 5);  // initiera som utångar PD4 och PD5
    DDRA |= (1 << 0) | (1 << 1);  // initiera PA0(40) och PA1(39)

    // väljer pwm-läge (fast pwm 8-bit)
    TCCR1A |= (1 << WGM10);
    TCCR1B |= (1 << WGM12);

    // enable pwm output, vi kopplar timern till output pinne
    TCCR1A |= (1 << COM1A1) |
              (1 << COM1B1);  // OC1B går HIGH → LOW vid compare match så PWM-signal
    // genereras automatiskt baserat på flaggan som sätts

    // prescaler 8 ty CS11
    TCCR1B |= (1 << CS11);
}

void USART_Transmit(unsigned char data) {
    // Vänta tills sändbuffert är tom
    while (!(UCSR0A & (1 << UDRE0)));

    // Skicka data
    UDR0 = data;  // skriver till UDRn I/O Registret
}

void set_speed_direction(uint8_t left, uint8_t right, bool left_fwd, bool right_fwd) {
    OCR1A = left;
    OCR1B = right;

    // Vänster riktning (PA1)
    if (left_fwd) {
        PORTA |= (1 << 1);
    } else {
        PORTA &= ~(1 << 1);
    }

    // Höger riktning (PA0)
    if (right_fwd) {
        PORTA |= (1 << 0);
    } else {
        PORTA &= ~(1 << 0);
    }
}

int main(void) {
    USART_Init(BAUD_VALUE);
    set_speed_direction(128, 128, true, true);

    while (1) {
        USART_Transmit(0xFF);

        // liten delay så det inte går maxhastighet
        for (long i = 0; i < 10000; i++);
    }
}
