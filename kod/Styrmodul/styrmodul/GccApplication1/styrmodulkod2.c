/*
 * GccApplication1.c
 *
 * Created: 2026-03-31 08:33:14
 * Author : hugan383
 */ 

/*
Tumregel:

Du ska använda volatile när:

-variabel ändras i interrupt
-variabel delas mellan ISR och main
-variabel är hårdvaruregister
*/

/*
#include <stdbool.h>
#include <avr/io.h>
#include <avr/interrupt.h>
#define F_CPU 16000000UL


#define SPI_DDR DDRB 
#define SS_PIN PB4 
#define MOSI_PIN PB5
#define SCK_PIN PB7 
#define SPI_PORT PORTB
#define UART_BUFFER_SIZE 64

volatile uint8_t rx_buffer[UART_BUFFER_SIZE]; //Skapar en array med storlek UART_BUFFER_SIZE allså 0-63
volatile uint8_t head = 0;
volatile uint8_t tail = 0;
// Head och tail till vår ringbuffer

void USART_Init( unsigned int baud )
{
	// Enable double speed
	UCSR0A = (1 << U2X0);
	// Set baud rate 
	UBRR0H = (unsigned char)(baud>>8);
	UBRR0L = (unsigned char)baud;
	// Enable tansmitter and reciver
	UCSR0B = (1<<RXEN0)|(1<<TXEN0);
	// 8 data bits, 1 stop bit (8N1)
	UCSR0C = (1 << UCSZ01) | (1 << UCSZ00);
}

void ISR_init()
{
	// UCSR0B är ju kontrollregistret för uart och RXCIE0 är av och på för interrupt RXCIE0 är bit 7 ("Recieve Complete Interrupt Enable")
	UCSR0B |= (1 << 7);
	sei(); 
}

void USART_Transmit(unsigned char data)
{
	// Vänta tills sändbuffert är tom
	while (!(UCSR0A & (1 << UDRE0)));

	// Skicka data
	UDR0 = data; // skriver till UDRn I/O Registret
}

ISR(USART0_RX_vect) // interrupt vektor för för USART0 Rx complete
{
	uint8_t data = UDR0; // Vi läser ur inbuffern direkt
	
	uint8_t next = (head + 1) % UART_BUFFER_SIZE; // Head + 1 modulo buffer_size. Kommer ge head + 1 förutom då head + 1 = 64 så blir next 0 och ringbuffern börjar om
	
	// nu kollar vi overflow
	if (next != tail)
	{
		rx_buffer[head] = data;
		head = next;	
	}
}

bool buffer() // Finns data i buffern?
{
	return head != tail;
}

uint8_t buffer_read()
{
	uint8_t data = rx_buffer[tail]; // Plocka ut det som är "äldst" ur buffern
	tail = (tail +1) % UART_BUFFER_SIZE; // Låt svansen stega ett steg framåt 
	return data; // returnera datan
}

void init_motors()
{
	//Sätt Dir-pinnarna (PA0, PA1) till utgångar
	DDRA |= (1 << DDA0) | (1 << DDA1);
	
	//Sätt PMW-pinnarna (PD4, PD5) till utgångar
	DDRD |= (1 << DDD4) | (1 << DDD5);
	
	//Config timer 1 för PMW 8-bit
	// COM1A1/COM1B1 gör att pinnen går låg vid match (Clear on Compare Match)
    // WGM10 sätter Timer 1 i 8-bit PWM mode
	TCCR1A |= (1 << COM1A1) | (1 << COM1B1) | (1 << WGM10);
	//Starta timern prescalad
	TCCR1B |= (1 << CS11) | (1 << CS10);
}


void set_speed_and_dir(uint8_t left, uint8_t right, bool left_fwd, bool right_fwd)
{
	OCR1A = left;
	OCR1B = right;
	
	if (!left_fwd)
	{
		PORTA |= (1 << PORTA0);
	}
	else 
	{
		PORTA &= ~(1 << PORTA0); //sätt Port40 /Vä till 0
	}
	if (!right_fwd)
	{
		PORTA |= (1 << PORTA1);
	}
	else
	{
		PORTA &= ~(1 << PORTA1); //sätt Port39 /Hö till 0
	}
		// Sätt riktning: Framåt (ena hög, andra låg)
		//PORTA |= (1 << PORTA0); //Vä == 1 == framåt
		//PORTA &= ~(1 << PORTA1); //Hö = 0 = bakåt
		// Sätt hastighet (0 till 255)
		//Dessa står för Output Compare för timer 1, för kanal A resp B
		
		
		//OCR1A = 32; //Så länge timer under 128 håll pinnen HÖG
		//OCR1B = 64; //^^ Ca 80% fart på motor 2
}



/////////SPI till LED-ramp//////


void SPI_init()
{
	//sätt som utgångar
	SPI_DDR |= (1 << MOSI_PIN) | (1 << SCK_PIN) | (1 << SS_PIN); 
	
	SPI_PORT &= ~(1 << SS_PIN);
	
	//  ställ in master, klocka och hastighet
	SPCR = (1 << SPE) | (1 << MSTR) | (1 << SPR0);
}


void SPI_Transmit(uint8_t data)
{
	//Starta överföring 
	SPDR = data;
	// Vänta tills överföringen är klar (SPIF flaggan sätts i SPSR) 
	while(!(SPSR & (1 << SPIF)));
}

void update_LED_ramp(uint8_t byte1, uint8_t byte2, uint8_t byte3)
{
	SPI_Transmit(byte1);
	SPI_Transmit(byte2);
	SPI_Transmit(byte3);
	
	SPI_PORT |= (1 << SS_PIN);  // Latch hög

	SPI_PORT &= ~(1 << SS_PIN); // Latch låg igen (redo för nästa
}

void init_LED()
{
	//börja med alla släckta 
	update_LED_ramp(0x00, 0x00, 0x00);
}

int main(void)
{
	USART_Init(207); //12 funkade lite
	
	uint8_t start, slut;
	uint8_t byte1, byte2, byte3;
	uint8_t x_val = 0;
	uint8_t y_val = 0;
	uint8_t left_speed = 0;
	uint8_t right_speed = 0;
	//bool x_dir = true;
	//bool y_dir = true;
	bool right_dir = true;
	bool left_dir = true;
	//nu tänker vi att x_val = Vä , y_val = Hö
	
	init_motors();
	
	SPI_init();
	init_LED();
	ISR_init();
	
	update_LED_ramp(0x00, 0x00, 0x00); // skicka in värden för att styra LED-ramp, Så inmatning med UART från Pi styr dessa värden.
	while (1)
	{
		if (buffer())
		{
			start = buffer_read();
		
		
			if (start == 'S') //för att stanna
			{
				set_speed_and_dir(0, 0, true, true);
			}
		
			else if (start == '[') //kolla startvektor
			{
				x_val = buffer_read();
				y_val = buffer_read();
			
				if (x_val == 'S')
				{
					x_val = 0;
				}
				if (y_val == 'S')
				{
					y_val = 0;
				}
				
		
				// Vi kan låta bit 7 (MSB) i x_val/y_val styra riktning?
				// Eller så skickar Pi:en en extra byte för riktning.
				// Här antar vi att Pi:en skickar x_val > 127 för framåt:
			
				//x_dir = (x_val > 127);
				//y_dir = (y_val > 127);
				//Vi maskar bort MSB för att sätta farten
				x_val = x_val & 0x7F;
				y_val = y_val & 0x7F;
				x_val = (x_val >> 1);
				right_speed = y_val - x_val;
				left_speed = y_val + x_val; 
				right_dir = (right_speed < 127);
				left_dir = (left_speed < 127);
				slut = buffer_read();
			
				if (slut == ']')
				{ // Validera att vi fick hela paketet
					set_speed_and_dir(right_speed,left_speed, right_dir, left_dir);
					//set_speed_and_dir(x_val,y_val,  x_dir, y_dir);
				}
			}
			
			else if(start =='{')
				{
					byte1 = buffer_read();
					byte2 = buffer_read();
					byte3 = buffer_read();
					slut = buffer_read();
					if(slut == '}')
					{
						update_LED_ramp(byte1, byte2, byte3);
					}
				}
		}
	}
}	

*/
	
/*
 * GccApplication1.c
 *
 * Created: 2026-03-31 08:33:14
 * Author : hugan383
 */ 

/*
Tumregel:

Du ska använda volatile när:

-variabel ändras i interrupt
-variabel delas mellan ISR och main
-variabel är hårdvaruregister
*/

#include <stdbool.h>
#include <avr/io.h>
#include <avr/interrupt.h>
#define F_CPU 16000000UL


#define SPI_DDR DDRB 
#define SS_PIN PB4 
#define MOSI_PIN PB5
#define SCK_PIN PB7 
#define SPI_PORT PORTB
#define UART_BUFFER_SIZE 64

volatile uint8_t rx_buffer[UART_BUFFER_SIZE]; //Skapar en array med storlek UART_BUFFER_SIZE allså 0-63
volatile uint8_t head = 0;
volatile uint8_t tail = 0;
// Head och tail till vår ringbuffer

void USART_Init( unsigned int baud )
{
	// Enable double speed
	UCSR0A = (1 << U2X0);
	/* Set baud rate */
	UBRR0H = (unsigned char)(baud>>8);
	UBRR0L = (unsigned char)baud;
	/* Enable tansmitter and reciver*/
	UCSR0B = (1<<RXEN0)|(1<<TXEN0);
	// 8 data bits, 1 stop bit (8N1)
	UCSR0C = (1 << UCSZ01) | (1 << UCSZ00);
}

void ISR_init()
{
	// UCSR0B är ju kontrollregistret för uart och RXCIE0 är av och på för interrupt RXCIE0 är bit 7 ("Recieve Complete Interrupt Enable")
	UCSR0B |= (1 << 7);
	sei(); 
}

void 
_Transmit(unsigned char data)
{
	// Vänta tills sändbuffert är tom
	while (!(UCSR0A & (1 << UDRE0)));

	// Skicka data
	UDR0 = data; // skriver till UDRn I/O Registret
}

ISR(USART0_RX_vect) // interrupt vektor för för USART0 Rx complete
{
	uint8_t data = UDR0; // Vi läser ur inbuffern direkt
	
	uint8_t next = (head + 1) % UART_BUFFER_SIZE; // Head + 1 modulo buffer_size. Kommer ge head + 1 förutom då head + 1 = 64 så blir next 0 och ringbuffern börjar om
	
	// nu kollar vi overflow
	if (next != tail)
	{
		rx_buffer[head] = data;
		head = next;	
	}
}

bool buffer() // Finns data i buffern?
{
	return head != tail;
}

uint8_t buffer_read()
{
	uint8_t data = rx_buffer[tail]; // Plocka ut det som är "äldst" ur buffern
	tail = (tail +1) % UART_BUFFER_SIZE; // Låt svansen stega ett steg framåt 
	return data; // returnera datan
}

void init_motors()
{
	//Sätt Dir-pinnarna (PA0, PA1) till utgångar
	DDRA |= (1 << DDA0) | (1 << DDA1);
	
	//Sätt PMW-pinnarna (PD4, PD5) till utgångar
	DDRD |= (1 << DDD4) | (1 << DDD5);
	
	//Config timer 1 för PMW 8-bit
	// COM1A1/COM1B1 gör att pinnen går låg vid match (Clear on Compare Match)
    // WGM10 sätter Timer 1 i 8-bit PWM mode
	TCCR1A |= (1 << COM1A1) | (1 << COM1B1) | (1 << WGM10);
	//Starta timern prescalad
	TCCR1B |= (1 << CS11) | (1 << CS10);
}


void set_speed_and_dir(uint8_t left, uint8_t right, bool left_fwd, bool right_fwd)
{
	OCR1A = left;
	OCR1B = right;
	
	if (!left_fwd)
	{
		PORTA |= (1 << PORTA0);
	}
	else 
	{
		PORTA &= ~(1 << PORTA0); //sätt Port40 /Vä till 0
	}
	if (!right_fwd)
	{
		PORTA |= (1 << PORTA1);
	}
	else
	{
		PORTA &= ~(1 << PORTA1); //sätt Port39 /Hö till 0
	}
		// Sätt riktning: Framåt (ena hög, andra låg)
		//PORTA |= (1 << PORTA0); //Vä == 1 == framåt
		//PORTA &= ~(1 << PORTA1); //Hö = 0 = bakåt
		// Sätt hastighet (0 till 255)
		//Dessa står för Output Compare för timer 1, för kanal A resp B
		
		
		//OCR1A = 32; //Så länge timer under 128 håll pinnen HÖG
		//OCR1B = 64; //^^ Ca 80% fart på motor 2
}



/////////SPI till LED-ramp//////


void SPI_init()
{
	//sätt som utgångar
	SPI_DDR |= (1 << MOSI_PIN) | (1 << SCK_PIN) | (1 << SS_PIN); 
	
	SPI_PORT &= ~(1 << SS_PIN);
	
	//  ställ in master, klocka och hastighet
	SPCR = (1 << SPE) | (1 << MSTR) | (1 << SPR0);
}


void SPI_Transmit(uint8_t data)
{
	//Starta överföring 
	SPDR = data;
	// Vänta tills överföringen är klar (SPIF flaggan sätts i SPSR) 
	while(!(SPSR & (1 << SPIF)));
}

void update_LED_ramp(uint8_t byte1, uint8_t byte2, uint8_t byte3)
{
	SPI_Transmit(byte1);
	SPI_Transmit(byte2);
	SPI_Transmit(byte3);
	
	SPI_PORT |= (1 << SS_PIN);  // Latch hög

	SPI_PORT &= ~(1 << SS_PIN); // Latch låg igen (redo för nästa
}

void init_LED()
{
	//börja med alla släckta 
	update_LED_ramp(0x00, 0x00, 0x00);
}

int main(void)
{
	USART_Init(207); //12 funkade lite
	
	uint8_t start, slut;
	uint8_t byte1, byte2, byte3;
	uint8_t x_val = 0;
	uint8_t y_val = 0;
	uint8_t left_speed = 0;
	uint8_t right_speed = 0;
	//bool x_dir = true;
	//bool y_dir = true;
	bool right_dir = true;
	bool left_dir = true;
	//nu tänker vi att x_val = Vä , y_val = Hö
	
	init_motors();
	
	SPI_init();
	init_LED();
	ISR_init();
	
	update_LED_ramp(0x00, 0x00, 0x00); // skicka in värden för att styra LED-ramp, Så inmatning med UART från Pi styr dessa värden.
	while (1)
	{
		if (buffer())
		{
			start = buffer_read();
		
		
			if (start == 'S') //för att stanna
			{
				set_speed_and_dir(0, 0, true, true);
			}
		
			else if (start == '[') //kolla startvektor
			{
				x_val = buffer_read();
				y_val = buffer_read();
			
				if (x_val == 'S')
				{
					x_val = 0;
				}
				if (y_val == 'S')
				{
					y_val = 0;
				}		
				
				if (x_val == 0)
				{
					left_dir = (y_val < 127);
					right_dir = (y_val < 127);
					y_val = y_val & 0x7F;
					right_speed = y_val;
					left_speed = y_val;
				}
				else if (y_val == 0)
				{
					left_dir = (x_val < 127);
					right_dir = (x_val > 127);	
					x_val = x_val & 0x7F;
					right_speed = x_val;
					left_speed = x_val;
				}
				else
				{				
					left_dir = (y_val < 127);
					right_dir = (y_val < 127);
					y_val = y_val & 0x7F;
					if (x_val > 127)
					{
						x_val = x_val & 0x7F;
						x_val = (x_val >> 1);
						right_speed = y_val - x_val;
						left_speed = y_val + x_val;
					}
					else
					{
						x_val = (x_val >> 1);
						right_speed = y_val + x_val;
						left_speed = y_val - x_val;
					}
				}
				
				slut = buffer_read();
			
				if (slut == ']')
				{ // Validera att vi fick hela paketet
					right_speed = (right_speed << 1);
					left_speed = (left_speed << 1);
					set_speed_and_dir(right_speed, left_speed, right_dir, left_dir);
					//set_speed_and_dir(x_val,y_val,  x_dir, y_dir);
				}
			}
			
			else if(start =='{')
				{
					byte1 = buffer_read();
					byte2 = buffer_read();
					byte3 = buffer_read();
					slut = buffer_read();
					if(slut == '}')
					{
						update_LED_ramp(byte1, byte2, byte3);
					}
				}
		}
	}
}	
