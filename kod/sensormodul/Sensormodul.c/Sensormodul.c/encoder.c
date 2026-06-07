#include "encoder.h"
#include <avr/interrupt.h>

static volatile uint32_t amn_n_right = 0;
static volatile uint32_t amn_n_left = 0;
static uint8_t amn_N = 40; //Antal �ppningar i kuggskiva
static uint32_t pi_D_scaled = 204165; //3,141*0.065*1000 = 3141*65 0.065m = 65mm
uint32_t p_R = 0;
uint32_t p_L = 0;


void setup_interrupt_encoder(void) 
{
	// 1. Nollst�ll bit 3 i DDRD f�r att s�tta PD2 som ing�ng H�
	DDRD &= ~(1 << DDD2);
	// Nollst�ll bit 4 f�r att s�tta PD3 som ing�ng V�
	DDRD &= ~(1 << DDD3);
	
	// 2. Aktivera internt pull-up h�
	PORTD |= (1 << PORTD2);
	// Aktivera intern pull-up V�
	PORTD |= (1 << PORTD3);
	
	// 3. Konfigurera INT0 f�r "Falling Edge" (ISC01=1, ISC00=0)
	// Detta g�r att avbrottet sker precis n�r str�len bryts.
	//F�r H�-sida
	EICRA |= (1 << ISC01);
	EICRA &= ~(1 << ISC00);
	// F�r V�-sida
	EICRA |= (1 << ISC11); 
	EICRA &= ~(1 << ISC10); 

	// 4. Aktivera externa avbrott f�r INT0
	EIMSK |= (1 << INT0);
	EIMSK |= (1 << INT1);
	
	DDRA |= (1 << DDA0); //Testa s�tta port A som utg�ng

	// 5. Aktivera globala avbrott
	sei();
}


// Avbrottsrutinen som k�rs n�r str�len bryts
ISR(INT0_vect)
{
	amn_n_right++;
	
	//PORTA ^= (1 << PORTA0);
}

ISR(INT1_vect)
{
	amn_n_left++;
	
	PORTA ^= (1 << PORTA0);
}

void send_str_dataflag()
{
	cli(); // St�ng av globala avbrott tempor�rt
	p_R = amn_n_right;
	p_L = amn_n_left;
	
	amn_n_right = 0;
	amn_n_left = 0;	
	sei(); // Sl� p� avbrott igen
}

uint32_t calc_dist_R(void) //uint32_t pulses ??
{
	//uint32_t p = amn_n_right; //kopierar
	//amn_n_right = 0; //nollst�ller direkt
	uint32_t dist_R = ((pi_D_scaled*p_R)/amn_N); //(2pi*)r*(antal pulser) / antal �ppningar
	//skala är i micrometer = 10*^-6
	return dist_R;
}

uint32_t calc_dist_L(void) //uint32_t pulses ??
{
	//uint32_t p = amn_n_left; //kopierar
	//amn_n_left = 0; //nollst�ller direkt
	uint32_t dist_L = ((pi_D_scaled*p_L)/amn_N); //(2pi*)r*(antal pulser) / antal �ppningar
	return dist_L;
}

