## Vecka 18 Utökad statusrapport (Grupp XX)(rapporteras tisdag v 19)

1. Vilken funktionalitet har roboten idag?
Just nu kan roboten köra manuellt. Det går att tända och släcka respektive LED-lampa på bommen genom gränssnittet. Vidare finns kod för att hantera och bearbeta Lidar-data. vi har även kod för autonomt läge men har inte fått det att fungera hittills. 
2. Vilken funktionalitet återstår?
Autonom kontrollerad och förutsägbar styrning. Vi behöver få banan att ändras om hinder är ivägen. Vi saknar beräkning och implementation för gödslingen generellt.
3. Beskriv eventuella tekniska problem.
Det i särklass största problemet är regleringen. vi försöker implementera en purepursuit-algoritm men har hittills inte lyckats. Vi får roboten att köra autonomt och ibland lyckas den följa en given rutt, men det är sporadiskt. Vi har dock ett par nya idéer som vi ska testa i Visionen. 
4. Hur mycket tid har ni kvar av budgeterade timmar?
Just nu har vi cirka 533 timmar kvar. 
5. Hur många timmar har respektive projektmedlem kvar att leverera (för att nå målet på 230 timmar)? Fyll i svaret i tabellen nedan.
    
    Kvarvarande arbetstid (timmar): 
    | Person     | Totalt budgeterat | Redovisade timmar | Kvar att leverera | 
    |------------|-------------------|-------------------|-------------------|
    | Gabriel    | 230               | 139               | 91                |
    | Hugo       | 230               | 157               | 73                |
    | Melker     | 230               | 150               | 80                |
    | Herman     | 230               | 161               | 69                |
    | Viking     | 230               | 155               | 75                |
    | Daniel     | 230               | 147               | 83                |
6. Hur ska de kvarvarande timmar fördelas för respektive projektmedlem över kvarvarande veckor? Fyll i svaret i tabellen nednan. 
    
    Arbetstidstabell (timmar/vecka): 
    | Person     | v19   | v20   | v21   | v22   | v23   | Totalt| 
    |------------|-------|-------|-------|-------|-------|-------|
    | Gabriel    | 30    | 20    | 20    | 10    | 11    | 91    |
    | Hugo       | 20    | 20    | 20    | 5     |  8    | 73    |
    | Melker     | 20    | 20    | 20    | 10    |  10   | 80    |
    | Herman     | 20    | 20    | 15    | 9     |  5    | 69    |
    | Viking     | 20    | 20    | 20    | 10    |  5    | 75    |
    | Daniel     | 20    | 20    | 20    | 13    |  10   |       |
    
8. Redovisa vilka aktiviteter som respektive person ska arbeta med:
    - Gabriel: Lidardata och hur den ska bearbetas
    - Hugo: LED-bom och optimeringsalgoritm (körväg)
    - Melker: Reglering och purepursuit
    - Herman: Reglering och purepursuit
    - Viking: Gränssnitt och överföring av data för visualisering. 
    - Daniel: Lidardata och hur den ska bearbetas
9.  Är arbetsbelastningen jämn i gruppen? 
    - Om inte, ange orsak och vilken åtgärd ni vidtar för att jämna ut belastningen.
    Vi anser att belastning är jämn över gruppen.
10. Beskriv eventuella samarbetsproblem.
Vi fungerar bra i grupp. 
11. Vilka framsteg har gjorts sedan förra tidrapporten?
Just nu går det oerhört trögt då vi har haft samma problem i en vecka och det är regleringen. Vissa framsteg har dock gjorts med Lidardatan, vi kan estimera avstånd till objekt och dess bredd. Vi har även lagt till funktioner så vi kan byta från autonomt till manuellt läge och vice versa. Vi har även gjort en simulerings-kod för att inte behöva boka Visionen hela tiden. 
12. Finns det några problem?
Ja, regleringen är väldig problematisk just nu. Vi har problem med att beräkna styrvinklar och styrriktningar. Detta är en flaskhals eftersom de andra delsystemen till viss del är beroende av detta. Vidare ser tidsbudgeten ut att bli svår att hålla. 
13. Vad ska göras kommande vecka?
Målet att genomföra en fusion av samtliga delsystem och på så sätt ha en fungerande autonom robot. Reglersystem ska bli färdigt först. 