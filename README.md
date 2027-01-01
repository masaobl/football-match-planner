# Football Match Planner

Spletna aplikacija za pomoč pri načrtovanju obiska nogometne tekme

Znotraj /footballXML se nahaja prva naloga

Znotraj /footballScrapping se nahaja druga naloga

Znotraj /sportOpenData se nahaja tretja naloga

Znotraj /footballLLM se nahaja četrta naloga

Znotraj /footballgrpc se nahaja peta naloga

Znotraj /footballNamedPipes se nahaja sedma naloga

Znotraj /footballRabbitMQ se nahaja osma naloga

#v ustreznem direktoriju zaženemo python app.py oziroma server /client.py


# Vzpovstavitev okolja

Aktiviraj virtualno okolje znotraj root projekta s: python -m venv .venv 
Nato ga aktiviraj s : .\.venv\Scripts\Activate.ps1 (ta vrstica je dovolj če je treba samo aktivirati obstoječe okolje; torej najprej: deactivate nato pa .\.venv\Scripts\Activate.ps1 )

# Namestitev knjižnic
Ko je .venv aktiviran naredimo: pip install -r requirements.txt

# Zagon projekta
V vseh terminalih moremo biti v root direktoriju (football-match-planner) in imeti v tem direktoriju zagnano virtualno okolje (.venv)
V enem terminalu iz root direktorija naredimo: python app.py
V drugem terminalu iz root direktorija naredimo za zagon poimenovane cevi serverja: python .\footballNamedPipes\pipe_server.py