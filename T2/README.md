# Pitfall! — INF1771


```powershell
python -m pip install pygame pyswip
python gmap.py mapa_facil.pl

```
Carlos Frederico Stern Sant'ana - 2511920 , 
Luis Felipe Gadelha - 2210308
Felipe Peixoto - 2211750
Usamos : 

1. A ausência de brisa, passos ou palmas descarta, respectivamente, poços, inimigos ou teletransportadores nos vizinhos ortogonais.
2. Se um sinal foi percebido e resta um único vizinho candidato, ele contém o perigo correspondente.
3. Um poço confirmado descarta outros poços em casas que compartilham com ele um vizinho ortogonal.
4. Confirmar um perigo em uma casa descarta os outros dois nessa mesma casa.
5. Uma casa é segura quando os três perigos foram descartados.

As regras são reaplicadas até que nenhum fato novo seja deduzido.
