# Prova de conceito

`01_tokenizacao.py` conta os braços do piloto de hipóteses.

`02_benchmark_modelos.py` compara português brasileiro e inglês no tokenizador de cada modelo do catálogo.

`03_custo.py` converte esses tokens em dólar com a tabela datada.

`04_gerar_e_avaliar.py` chama os modelos, mede formato, alucinação verificável e reprompt, e só publica a razão de Claude, Gemini ou Sabiá quando a API devolve a contagem.

`05_controlado.py` confere a forma controlada e conta a H6. A H7 fica sem número.

`06_contar_tokens_claude.py` conta a razão PT/EN do Claude pelo `count_tokens`, que não cobra por contagem nem gera resposta, mas exige conta com saldo de créditos. Pede a chave num prompt oculto, por isso fica fora do bloco abaixo. Com a chave exportada, o `04` daquele bloco passa a cobrar.

`07_contar_tokens_gemini.py` conta a razão PT/EN do Gemini pelo `countTokens`, com a mecânica do `06`. Ignora chave exportada e pede sempre no prompt oculto.

`08_abreviacoes.py` monta o braço `pt_abreviado` da v3 com o mapa registrado e conta a H9 e o léxico de abreviações. `--checar` só mostra e valida o braço, sem contar.

`09_compreensao_abreviacoes.py` decide a H10: gera respostas aos braços coloquial e abreviado no Gemini 3.8 Flash, três vezes cada, e aplica a checagem automática. As escolhas que o registro da v3 não fixou (temperatura, ordem, regra de decisão com duas leituras) estão no início do arquivo e valem desde antes da primeira resposta. `--plano` lista as 72 chamadas sem gerar.

Não há notebook nesta versão. O script roda igual em CI e não depende de célula executada à mão. Um notebook, se entrar depois, deve chamar este arquivo em vez de copiar a contagem.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python poc/01_tokenizacao.py
.venv/bin/python poc/02_benchmark_modelos.py
.venv/bin/python poc/03_custo.py
.venv/bin/python poc/04_gerar_e_avaliar.py
.venv/bin/python poc/05_controlado.py
```
