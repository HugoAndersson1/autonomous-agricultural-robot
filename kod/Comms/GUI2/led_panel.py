import tkinter as tk
######

    #Bom logik

#####

class LedPanel:
    def __init__(self, parent, master_logic):
        self.parent = parent
        self.master = master_logic
        
        # 1. Skapa variablerna för de 24 LED-lamporna
        # Vi sparar dem i denna klass, men master kan nå dem via self.led_panel.led_vars
        self.bom()
        
        # 2. Bygg panelen
        self.bom_panel()

    def turn_all_leds_on(self):
        # Sätt alla variabler till 1 och skicka uppdatering
        for var in self.led_vars:
            var.set(1)
        self.send_led_update()

    def turn_all_leds_off(self):
        # Sätt alla variabler till 0 och skicka uppdatering
        for var in self.led_vars:
            var.set(0)
        self.send_led_update()

    def send_led_update(self):
        # if self.is_stopped:
        # Valfritt: Ta bort denna varning om man ska kunna tända lampor när roboten står still
        # return

        # Konvertera listan med 24 st 1:or och 0:or till tre 8-bitars tal (bytes)
        # Bitar shiftas (<<) till rätt position för att bygga byten
        byte3 = sum(self.led_vars[i].get() << i for i in range(8))
        byte2 = sum(self.led_vars[i + 8].get() << i for i in range(8))
        byte1 = sum(self.led_vars[i + 16].get() << i for i in range(8))

        self.master.send_robot_command("LED", byte1, byte2, byte3)  # får ändra sedan

        print(
            f"Kolla nu borde vi skicka nollor byte1: {byte1} byte2: {byte2} byte3: {byte3}"
        )
        print(byte1, byte2, byte3)

    #######

            #Bom panel Tinker

    #####
    def bom(self):
            self.led_vars = [tk.IntVar(value=0) for _ in range(24)]

    def bom_panel(self):
            self.bom_frame = tk.LabelFrame(
                self.parent,
                text="Bom-belysning (24 LEDs)",
                font=("Arial", 12, "bold"),
                padx=10,
                pady=10,
            )
            self.bom_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(10, 0))

            # Ram för alla kryssrutor
            checkbox_frame = tk.Frame(self.bom_frame)
            checkbox_frame.pack(side=tk.TOP, pady=5)

            # Skapa 24 kryssrutor fördelat på 2 rader (12 per rad)
            for i in range(24):
                row = i // 12
                col = i % 12
                # Varje knapp triggar send_led_update direkt när man klickar
                cb = tk.Checkbutton(
                    checkbox_frame,
                    text=f"{i+1}",
                    variable=self.led_vars[i],
                    command=self.send_led_update,
                    font=("Arial", 10),
                )
                cb.grid(row=row, column=col, padx=5, pady=2)

            # Ram för huvudknapparna
            btn_frame = tk.Frame(self.bom_frame)
            btn_frame.pack(side=tk.TOP, pady=10)

            tk.Button(
                btn_frame,
                text="TÄND ALLA",
                font=("Arial", 10, "bold"),
                command=self.turn_all_leds_on,
                width=15,
            ).pack(side=tk.LEFT, padx=10)

            tk.Button(
                btn_frame,
                text="SLÄCK ALLA",
                bg="lightgray",
                font=("Arial", 10, "bold"),
                command=self.turn_all_leds_off,
                width=15,
            ).pack(side=tk.LEFT, padx=10)