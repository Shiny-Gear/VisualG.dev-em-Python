#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VisuAlg.py - Interpretador de VisuAlg / Portugol em Python
===========================================================

Um "VisuAlg.dev" para rodar no VS Code (ou em qualquer terminal) usando apenas
a biblioteca padrão do Python (3.8+). Interface gráfica em tkinter.

USO
    python visualg.py                       abre a interface gráfica
    python visualg.py programa.alg          abre o arquivo na interface gráfica
    python visualg.py --celular             força a interface de celular
    python visualg.py --pc                  força a interface de computador
    python visualg.py --cli programa.alg    executa direto no terminal
    python visualg.py --passo programa.alg  depurador passo a passo no terminal

INTERFACE ADAPTATIVA
    No PC a janela é a de sempre. No Android (Pydroid 3, etc.) o programa abre
    automaticamente uma interface para celular: botões grandes que se ajustam à
    largura da tela, editor e painéis (Variáveis / Console) que se reorganizam
    em retrato e paisagem, e menu Exibir para ajustar o tamanho da fonte.
    Dá para trocar a qualquer momento em Ajuda > Interface (ou pela variável
    de ambiente VISUALG_UI = mobile | desktop).

DEPURADOR QUE VOLTA NO TEMPO
    Cada passo executado é gravado (linha, variáveis, pilha de chamadas e saída
    do console). "Voltar" apenas navega pelo histórico gravado, então você pode
    voltar quantas linhas quiser e depois avançar de novo, sem repetir efeitos
    (nem pedir os valores do leia outra vez).

ATALHOS (interface gráfica)
    F5 executar | F6 pausar | F10 passo | Shift+F10 voltar | Shift+F5 parar
    Ctrl+R reiniciar | F9 breakpoint na linha do cursor (ou clique nos números)
    Ctrl+O abrir | Ctrl+S salvar | Ctrl+N novo

LINGUAGEM SUPORTADA
    Estrutura   algoritmo "nome" / var / const / procedimento / funcao / inicio / fimalgoritmo
    Tipos       inteiro, real, caractere (literal), logico, vetor [a..b, c..d] de tipo
    E/S         escreva, escreval (com formatação valor:largura:decimais), leia,
                limpatela, pausa, aleatorio on/off/min,max
    Atribuição  <-  (ou :=)
    Operadores  + - * /  \\ (div inteira)  % ou mod  div  ^  = <> < > <= >=  e ou nao xou
    Condicional se/entao/senao/fimse, escolha/caso/outrocaso/fimescolha
    Repetição   para/de/ate/passo/faca/fimpara, enquanto/faca/fimenquanto,
                repita/ate, interrompa
    Subprogramas procedimento/fimprocedimento, funcao/fimfuncao, retorne,
                passagem por valor ou por referência (var), recursão
    Funções     abs arccos arcsen arctan cos cotan exp grauprad int log logn pi quad
                raizq rand randi sen tan radpgrau compr copia maiusc minusc pos asc
                carac numpcarac caracpnum
"""

import sys
import os
import re
import json
import textwrap
import math
import random
import time
import unicodedata

try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    from tkinter import font as tkfont
except Exception:  # tkinter pode não existir em alguns ambientes
    tk = None

sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))

# ----------------------------------------------------------------------------
#  Configurações
# ----------------------------------------------------------------------------
STRICT_TYPES = True        # como no VisuAlg: atribuir real a variável inteira é erro
MAX_DEPTH = 200            # profundidade máxima de chamadas (recursão)
MAX_OUT = 3000000          # limite de caracteres de saída
MAX_ARRAY = 2000000        # limite de elementos por vetor
MAX_HISTORY = 30000        # passos gravados para o "voltar"
MAX_WEIGHT = 10000000      # limite de memória do histórico (elementos copiados)

# Plataforma: no Android (Pydroid 3 etc.) usamos a interface de celular.
IS_ANDROID = (sys.platform in ('android', 'ios') or hasattr(sys, 'getandroidapilevel')
              or any(k in os.environ for k in ('ANDROID_ROOT', 'ANDROID_DATA', 'ANDROID_ARGUMENT')))


# Créditos (botão "Créditos" e menu Ajuda > Créditos)
CREDITOS_EQUIPE = 'Shiny Gear'
CREDITOS_MEMBROS = ('Pedro Ricardo', 'Ricardo Daniel', 'João Vitor',
                    'Guilherme Thomaz', 'Daniel Marques', 'João Guilherme')
CREDITOS_MENTOR = 'Gabriel Costa'
CREDITOS_DESCRICAO = (
    'Este projeto foi criado para ajudar as pessoas que ensinam a linguagem de programação '
    'VisuAlg.dev e não conseguem fazê-lo porque os servidores do site ficam caindo por muito '
    'tempo, prejudicando os educadores da linguagem.\n\n'
    'Este código serve para ter o VisuAlg.dev sem a necessidade de esperar o servidor do site '
    'voltar ao normal.')


def texto_creditos(width=None):
    desc = CREDITOS_DESCRICAO
    if width:      # caixa de mensagem simples não quebra linha sozinha em alguns celulares
        desc = '\n\n'.join(textwrap.fill(par, width) for par in desc.split('\n\n'))
    return ('Criado pela empresa %s\n\n'
            'Membros da equipe\n%s\n\n'
            'Mentor\n  • %s\n\n'
            'Sobre o projeto\n%s'
            % (CREDITOS_EQUIPE, '\n'.join('  • ' + m for m in CREDITOS_MEMBROS),
               CREDITOS_MENTOR, desc))


def creditos_blocos():
    b = [('h', 'Criado pela empresa %s' % CREDITOS_EQUIPE), ('h2', 'Membros da equipe')]
    b += [('li', m) for m in CREDITOS_MEMBROS]
    b += [('h2', 'Mentor'), ('li', CREDITOS_MENTOR), ('h2', 'Sobre o projeto')]
    b += [('p', par) for par in CREDITOS_DESCRICAO.split('\n\n')]
    return b


# ----------------------------------------------------------------------------
#  Documentação (Ajuda > Documentação) e créditos
#  Blocos: ('h', título) ('h2', subtítulo) ('p', texto) ('li', item)
#          ('code', programa completo [, entrada de teclado p/ os testes]) ('syn', modelo de sintaxe)
#  No texto: `código` e **negrito**.
# ----------------------------------------------------------------------------
DOCS_RODAPE = 'Baseada na documentação do visualg.dev'

DOCS = [
    ('Introdução', [
        ('h', 'Formato Básico do Pseudocódigo'),
        ('p', 'Todo algoritmo no VisuAlg segue a estrutura abaixo:'),
        ('code', r'''algoritmo "NomeDoAlgoritmo"
var
   // Seção de declarações
inicio
   // Seção de comandos
fimalgoritmo'''),
        ('li', '`algoritmo` — palavra-chave obrigatória, seguida do nome do algoritmo entre aspas duplas.'),
        ('li', '`var` — inicia a seção de declaração de variáveis e constantes.'),
        ('li', '`inicio` — marca o começo da seção de comandos executáveis.'),
        ('li', '`fimalgoritmo` — encerra o algoritmo.'),
        ('h', 'Modelo com cabeçalho de documentação'),
        ('p', 'É uma boa prática incluir um bloco de comentários logo após a declaração do algoritmo, '
              'registrando informações como autor, data e finalidade do código:'),
        ('code', r'''algoritmo "MeuAlgoritmo"

// Disciplina: Nome da Disciplina
// Professor: Nome do Professor
// Descrição: Breve descrição do que o algoritmo faz
// Autor(a): Nome do(a) aluno(a)
// Data: 00/00/0000

var
   // Declaração de variáveis

inicio
   // Comandos

fimalgoritmo'''),
        ('h', 'Comentários'),
        ('p', 'Comentários são trechos de texto ignorados durante a execução. São utilizados para documentar, '
              'explicar ou desativar partes do código.'),
        ('li', '**Comentário de linha**: qualquer texto após `//` é ignorado até o final da linha.'),
        ('li', '**Comentário de bloco**: texto delimitado por `{` e `}` é ignorado (pode ocupar várias linhas).'),
        ('code', r'''algoritmo "comentarios"
{ Este comentário
  ocupa duas linhas }
inicio
   escreval("Olá!")   // comentário no fim da linha
fimalgoritmo'''),
        ('h', 'Tipos de dados'),
        ('li', '`inteiro` — números inteiros, como `10` ou `-3`.'),
        ('li', '`real` — números com casas decimais, como `3.14`.'),
        ('li', '`caractere` — texto entre aspas, como `"VisuAlg"`.'),
        ('li', '`logico` — apenas `verdadeiro` ou `falso`.'),
        ('li', '`vetor` — conjunto de valores do mesmo tipo (de uma ou duas dimensões).'),
        ('h', 'Variáveis, constantes e atribuição'),
        ('p', 'Variáveis são declaradas na seção `var`, com o nome, dois pontos e o tipo. Constantes ficam em '
              '`const`. O sinal `<-` (ou `:=`) guarda um valor em uma variável. O VisuAlg não diferencia '
              'maiúsculas de minúsculas: `Idade` e `idade` são a mesma variável.'),
        ('code', r'''algoritmo "declaracoes"
const
   LIMITE = 10
var
   nome: caractere
   idade: inteiro
   preco, desconto: real
   aprovado: logico
   notas: vetor [1..5] de real
   matriz: vetor [1..3, 1..3] de inteiro
inicio
   idade <- 15
   notas[1] <- 8.5
   matriz[2, 3] <- 7
   escreval(idade, " ", notas[1], " ", matriz[2, 3], " ", LIMITE)
fimalgoritmo'''),
    ]),

    ('Operadores', [
        ('h', 'Aritméticos'),
        ('li', '`+` soma, `-` subtração e `*` multiplicação.'),
        ('li', '`/` divisão com casas decimais: `17 / 5` vale `3.4`.'),
        ('li', '`\\` e `div` — divisão inteira: `17 \\ 5` vale `3`.'),
        ('li', '`mod` ou `%` — resto da divisão: `17 mod 5` vale `2`.'),
        ('li', '`^` — potenciação: `17 ^ 2` vale `289`.'),
        ('code', r'''algoritmo "aritmeticos"
var
   a, b: inteiro
inicio
   a <- 17
   b <- 5
   escreval("a + b = ", a + b)
   escreval("a - b = ", a - b)
   escreval("a * b = ", a * b)
   escreval("a / b = ", a / b)
   escreval("a \ b = ", a \ b)
   escreval("a mod b = ", a mod b)
   escreval("a ^ 2 = ", a ^ 2)
fimalgoritmo'''),
        ('h', 'Atribuição'),
        ('p', 'Use `<-` (ou `:=`) para guardar um valor em uma variável. O lado esquerdo é sempre a variável '
              'e o direito, a expressão que será calculada:'),
        ('syn', 'total <- preco * quantidade'),
        ('h', 'Relacionais'),
        ('li', '`=` igual, `<>` diferente.'),
        ('li', '`<` menor, `>` maior, `<=` menor ou igual, `>=` maior ou igual.'),
        ('p', 'O resultado de uma comparação é sempre `verdadeiro` ou `falso`.'),
        ('h', 'Lógicos'),
        ('li', '`e` — verdadeiro somente se os dois lados forem verdadeiros.'),
        ('li', '`ou` — verdadeiro se pelo menos um dos lados for verdadeiro.'),
        ('li', '`xou` — ou exclusivo: verdadeiro se apenas um dos lados for verdadeiro.'),
        ('li', '`nao` — inverte o valor: `nao verdadeiro` é `falso`.'),
        ('code', r'''algoritmo "logicos"
var
   a, b: inteiro
inicio
   a <- 17
   b <- 5
   escreval((a > b) e (b > 10))
   escreval((a > b) ou (b > 10))
   escreval((a > b) xou (b > 1))
   escreval(nao (a > b))
   escreval(a <> b, " ", a = 17)
fimalgoritmo'''),
        ('h', 'Precedência'),
        ('p', 'Quando uma expressão tem vários operadores, a ordem de avaliação é a seguinte (da maior para a menor prioridade):'),
        ('li', '1º  `^`'),
        ('li', '2º  sinal de negativo, como em `-x`'),
        ('li', '3º  `*`  `/`  `\\`  `%`  `div`  `mod`'),
        ('li', '4º  `+`  `-`'),
        ('li', '5º  `=`  `<>`  `<`  `>`  `<=`  `>=`'),
        ('li', '6º  `nao`'),
        ('li', '7º  `e`'),
        ('li', '8º  `ou`  `xou`'),
        ('p', 'Use parênteses para deixar a ordem explícita: `2 + 3 * 4` vale `14`, mas `(2 + 3) * 4` vale `20`.'),
    ]),

    ('E/S', [
        ('h', 'Saída de dados'),
        ('p', '`escreva` mostra valores no console sem mudar de linha. `escreval` faz o mesmo e pula para a '
              'próxima linha no final. Separe os valores com vírgulas.'),
        ('syn', '''escreva(valor1, valor2, ...)
escreval(valor1, valor2, ...)'''),
        ('h', 'Entrada de dados'),
        ('p', '`leia` espera o usuário digitar um valor e o guarda na variável. O valor é convertido de acordo '
              'com o tipo da variável; números reais aceitam vírgula ou ponto. Quando o programa chega em um '
              '`leia`, aparece um campo na parte de baixo do console: digite o valor e aperte Enter (ou Enviar).'),
        ('syn', '''leia(variavel)
leia(variavel1, variavel2)'''),
        ('code', r'''algoritmo "entrada_saida"
var
   nome: caractere
   idade: inteiro
   altura: real
inicio
   escreva("Qual é o seu nome? ")
   leia(nome)
   escreva("Idade: ")
   leia(idade)
   escreva("Altura em metros: ")
   leia(altura)
   escreval("Olá, ", nome, "!")
   escreval("Você tem ", idade, " anos e ", altura:4:2, " m.")
fimalgoritmo''', 'Ana\n15\n1,70\n'),
        ('h', 'Formatação da saída'),
        ('p', 'Depois do valor, `:largura` reserva essa quantidade de espaços e alinha o valor à direita. '
              'Com `:largura:decimais`, o número também é mostrado com a quantidade de casas decimais indicada.'),
        ('code', r'''algoritmo "formatacao"
inicio
   escreval(3.14159:8:2)
   escreval(2:5)
   escreval(10 / 3:0:3)
fimalgoritmo'''),
        ('h', 'Outros comandos'),
        ('li', '`limpatela` — limpa o console.'),
        ('li', '`pausa` — suspende a execução; continue com Passo ou Executar.'),
        ('li', '`aleatorio on` / `aleatorio off` — liga ou desliga o modo em que o `leia` sorteia o valor em vez de esperar a digitação.'),
        ('li', '`aleatorio min, max` — liga o modo e limita o sorteio ao intervalo de `min` a `max`.'),
        ('code', r'''algoritmo "sorteio"
var
   dado: inteiro
inicio
   aleatorio 1, 6
   leia(dado)
   escreval("Saiu o número ", dado)
   aleatorio off
fimalgoritmo'''),
    ]),

    ('Condicionais', [
        ('h', 'se / entao / senao'),
        ('p', 'Executa comandos somente quando a condição é verdadeira. O `senao` é opcional.'),
        ('syn', '''se <condição> entao
   // executa se for verdadeira
senao
   // executa se for falsa
fimse'''),
        ('code', r'''algoritmo "condicional"
var
   nota: real
inicio
   nota <- 7.5
   se nota >= 7 entao
      escreval("Aprovado")
   senao
      se nota >= 5 entao
         escreval("Recuperação")
      senao
         escreval("Reprovado")
      fimse
   fimse
fimalgoritmo'''),
        ('h', 'Condições compostas'),
        ('p', 'Combine condições com `e`, `ou` e `nao`. Use parênteses em cada comparação:'),
        ('code', r'''algoritmo "composta"
var
   idade: inteiro
inicio
   idade <- 16
   se (idade >= 12) e (idade <= 17) entao
      escreval("Adolescente")
   fimse
fimalgoritmo'''),
        ('h', 'escolha / caso'),
        ('p', 'Compara uma expressão com vários valores possíveis. Cada `caso` aceita um valor, vários valores '
              'separados por vírgula ou um intervalo (com `ate` ou `..`). O `outrocaso` roda quando nenhum caso combina.'),
        ('syn', '''escolha <expressão>
caso 1
   // um valor
caso 2, 3
   // vários valores
caso 4 ate 6
   // um intervalo
outrocaso
   // nenhum dos anteriores
fimescolha'''),
        ('code', r'''algoritmo "menu"
var
   opcao: inteiro
inicio
   opcao <- 3
   escolha opcao
   caso 1
      escreval("Cadastrar")
   caso 2, 3
      escreval("Consultar ou alterar")
   caso 4 ate 6
      escreval("Relatórios")
   outrocaso
      escreval("Opção inválida")
   fimescolha
fimalgoritmo'''),
    ]),

    ('Repetição', [
        ('h', 'para / de / ate / faca'),
        ('p', 'Repete um número conhecido de vezes. A variável de controle vai do valor inicial até o final; '
              'use `passo` para mudar o incremento (ele pode ser negativo, para contar de trás para frente).'),
        ('syn', '''para <variável> de <início> ate <fim> [passo <n>] faca
   // comandos
fimpara'''),
        ('code', r'''algoritmo "para"
var
   i: inteiro
inicio
   para i de 1 ate 5 faca
      escreva(i, " ")
   fimpara
   escreval("")
   para i de 10 ate 0 passo -5 faca
      escreva(i, " ")
   fimpara
   escreval("")
fimalgoritmo'''),
        ('h', 'enquanto / faca'),
        ('p', 'Testa a condição **antes** de cada repetição. Se ela já começar falsa, o bloco não executa nenhuma vez.'),
        ('syn', '''enquanto <condição> faca
   // comandos
fimenquanto'''),
        ('code', r'''algoritmo "enquanto"
var
   n, soma: inteiro
inicio
   n <- 1
   soma <- 0
   enquanto n <= 5 faca
      soma <- soma + n
      n <- n + 1
   fimenquanto
   escreval("Soma de 1 a 5: ", soma)
fimalgoritmo'''),
        ('h', 'repita / ate'),
        ('p', 'Executa o bloco e só depois testa a condição: roda pelo menos uma vez e **repete até** a condição ficar verdadeira.'),
        ('syn', '''repita
   // comandos
ate <condição>'''),
        ('code', r'''algoritmo "repita"
var
   n: inteiro
inicio
   n <- 1
   repita
      escreva(n, " ")
      n <- n * 2
   ate n > 100
   escreval("")
fimalgoritmo'''),
        ('h', 'interrompa'),
        ('p', 'Sai imediatamente do laço mais interno (`para`, `enquanto` ou `repita`).'),
        ('code', r'''algoritmo "interrompa"
var
   i: inteiro
inicio
   para i de 1 ate 10 faca
      se i * i > 30 entao
         interrompa
      fimse
      escreva(i, " ")
   fimpara
   escreval("")
fimalgoritmo'''),
    ]),

    ('Subprogramas', [
        ('p', 'Subprogramas dividem o algoritmo em partes menores e reutilizáveis. Eles são declarados depois da '
              'seção `var` e antes do `inicio` principal. Há dois tipos: **procedimentos**, que executam uma tarefa, '
              'e **funções**, que devolvem um valor (veja a aba Funções).'),
        ('h', 'Procedimentos'),
        ('syn', '''procedimento nome(parâmetro: tipo, ...)
var
   // variáveis locais (opcional)
inicio
   // comandos
fimprocedimento'''),
        ('p', 'Para usar o procedimento, escreva o nome com os argumentos entre parênteses. Variáveis declaradas '
              'dentro dele são **locais**: só existem enquanto ele executa.'),
        ('code', r'''algoritmo "procedimento"

procedimento saudacao(nome: caractere)
inicio
   escreval("Olá, ", nome, "!")
fimprocedimento

inicio
   saudacao("Ana")
   saudacao("Bruno")
fimalgoritmo'''),
        ('h', 'Passagem por valor e por referência'),
        ('p', 'Por padrão, o parâmetro recebe uma **cópia** do valor: alterá-lo dentro do subprograma não muda a '
              'variável original. Com `var` antes do parâmetro, ele é passado **por referência** e as alterações '
              'valem também para quem chamou.'),
        ('code', r'''algoritmo "subprogramas"
var
   a, b: inteiro

procedimento troca(var x, y: inteiro)
var
   t: inteiro
inicio
   t <- x
   x <- y
   y <- t
fimprocedimento

inicio
   a <- 3
   b <- 8
   escreval("Antes:  a=", a, " b=", b)
   troca(a, b)
   escreval("Depois: a=", a, " b=", b)
fimalgoritmo'''),
        ('h', 'Recursão'),
        ('p', 'Um subprograma pode chamar a si mesmo. Garanta que exista uma condição de parada; sem ela, a execução '
              'termina com erro de estouro de pilha.'),
        ('code', r'''algoritmo "recursao"

procedimento contagem(n: inteiro)
inicio
   se n > 0 entao
      escreva(n, " ")
      contagem(n - 1)
   fimse
fimprocedimento

inicio
   contagem(5)
   escreval("")
fimalgoritmo'''),
    ]),

    ('Funções', [
        ('h', 'Funções criadas por você'),
        ('p', 'Uma função é um subprograma que **devolve um valor** com `retorne`. O tipo do resultado vem depois '
              'dos parâmetros, depois dos dois pontos.'),
        ('syn', '''funcao nome(parâmetro: tipo, ...): tipoDoResultado
var
   // variáveis locais (opcional)
inicio
   // comandos
   retorne valor
fimfuncao'''),
        ('code', r'''algoritmo "funcoes"
var
   n: inteiro

funcao fatorial(x: inteiro): inteiro
inicio
   se x <= 1 entao
      retorne 1
   fimse
   retorne x * fatorial(x - 1)
fimfuncao

funcao media(a, b: real): real
inicio
   retorne (a + b) / 2
fimfuncao

inicio
   para n de 1 ate 5 faca
      escreval(n, "! = ", fatorial(n))
   fimpara
   escreval("Média: ", media(7, 8.5))
fimalgoritmo'''),
        ('h', 'Funções matemáticas internas'),
        ('li', '`abs(x)` — valor absoluto.'),
        ('li', '`raizq(x)` — raiz quadrada.'),
        ('li', '`quad(x)` — x elevado ao quadrado.'),
        ('li', '`exp(base, expoente)` — potência.'),
        ('li', '`int(x)` — parte inteira, descartando as casas decimais.'),
        ('li', '`log(x)` — logaritmo na base 10.  `logn(x)` — logaritmo natural.'),
        ('li', '`pi` — o valor de π (3,14159...).'),
        ('li', '`sen(x)`, `cos(x)`, `tan(x)`, `cotan(x)` — trigonométricas, com x em radianos.'),
        ('li', '`arcsen(x)`, `arccos(x)`, `arctan(x)` — inversas das trigonométricas (resultado em radianos).'),
        ('li', '`grauprad(x)` converte graus em radianos; `radpgrau(x)` converte radianos em graus.'),
        ('li', '`rand` — número real aleatório entre 0 e 1.  `randi(n)` — inteiro aleatório de 0 até n-1.'),
        ('h', 'Funções de texto'),
        ('li', '`compr(texto)` — quantidade de caracteres.'),
        ('li', '`copia(texto, início, quantidade)` — pedaço do texto; a primeira posição é 1.'),
        ('li', '`maiusc(texto)` e `minusc(texto)` — converte para maiúsculas ou minúsculas.'),
        ('li', '`pos(parte, texto)` — posição em que a parte aparece no texto (0 se não aparecer).'),
        ('li', '`asc(caractere)` — código do caractere.  `carac(código)` — caractere de um código.'),
        ('li', '`numpcarac(número)` — converte número em texto.  `caracpnum(texto)` — converte texto em número.'),
        ('code', r'''algoritmo "internas"
var
   nome: caractere
inicio
   nome <- "VisuAlg"
   escreval(raizq(16), " ", quad(5), " ", exp(2, 10), " ", abs(-7))
   escreval(int(3.9), " ", log(1000), " ", pi:6:4)
   escreval(compr(nome), " ", maiusc(nome), " ", minusc(nome))
   escreval(copia(nome, 1, 4), " ", pos("Alg", nome), " ", asc("A"), " ", carac(66))
   escreval(numpcarac(42), " ", caracpnum("3.5") * 2)
fimalgoritmo'''),
    ]),
]



# Temas. 'claro' = cores originais (nada é alterado). 'pb' = preto e branco: fundo preto, texto
# branco e tons de cinza; a linha em execução e a seleção ficam em vídeo inverso.
TEMA_PB = dict(
    bg='#000000', fg='#ffffff',
    chrome='#1c1c1c', hover='#3a3a3a', press='#5a5a5a',   # botões, abas, cabeçalhos
    line='#808080', dim='#6a6a6a',                          # bordas / texto desabilitado
    gutter_bg='#111111', gutter_fg='#9a9a9a',
    sel_bg='#ffffff', sel_fg='#000000',
    tags={'kw': dict(foreground='#ffffff'), 'ty': dict(foreground='#d9d9d9'),
          'fn': dict(foreground='#e6e6e6'), 'str': dict(foreground='#b3b3b3'),
          'com': dict(foreground='#7a7a7a'), 'num': dict(foreground='#ffffff'),
          'cur': dict(background='#ffffff', foreground='#000000'),
          'err': dict(background='#8c8c8c', foreground='#ffffff')})
TEMAS = {'claro': None, 'pb': TEMA_PB}

CONFIG_PATH = os.environ.get('VISUALG_CONFIG') or os.path.join(os.path.expanduser('~'), '.visualg_py.json')


def load_prefs():
    try:
        with open(CONFIG_PATH, encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def save_prefs(**kw):
    d = load_prefs()
    d.update(kw)
    try:
        with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)
    except Exception:
        pass


def want_mobile(mode='auto'):
    """mode: 'auto' | 'desktop' | 'mobile'. Em 'auto' vale VISUALG_UI e, depois, a plataforma."""
    mode = (mode or 'auto').strip().lower()
    if mode == 'auto':
        env = os.environ.get('VISUALG_UI', '').strip().lower()
        if env in ('mobile', 'celular', 'phone'):
            mode = 'mobile'
        elif env in ('desktop', 'pc', 'computador'):
            mode = 'desktop'
    if mode == 'mobile':
        return True
    if mode == 'desktop':
        return False
    return IS_ANDROID


# ============================================================================
#  1. ERROS
# ============================================================================
class VGError(Exception):
    def __init__(self, msg, line=None):
        Exception.__init__(self, msg)
        self.msg = msg
        self.line = line


class _Break(Exception):
    pass


class _Return(Exception):
    def __init__(self, value=None):
        Exception.__init__(self)
        self.value = value


# ============================================================================
#  2. ANALISADOR LÉXICO
# ============================================================================
KEYWORDS = {
    'algoritmo', 'var', 'const', 'inicio', 'fimalgoritmo',
    'inteiro', 'real', 'caractere', 'caracter', 'literal', 'logico', 'vetor', 'de',
    'se', 'entao', 'senao', 'fimse',
    'enquanto', 'faca', 'fimenquanto', 'repita', 'ate',
    'para', 'passo', 'fimpara',
    'escolha', 'caso', 'outrocaso', 'fimescolha', 'interrompa',
    'procedimento', 'fimprocedimento', 'funcao', 'fimfuncao', 'retorne',
    'escreva', 'escreval', 'leia', 'limpatela', 'pausa', 'aleatorio',
    'timer', 'cronometro', 'arquivo', 'debug',
    'e', 'ou', 'nao', 'xou', 'div', 'mod', 'verdadeiro', 'falso',
}
TYPE_KW = {'inteiro': 'inteiro', 'real': 'real', 'caractere': 'caractere',
           'caracter': 'caractere', 'literal': 'caractere', 'logico': 'logico'}
END_KW = {'fimse', 'senao', 'fimpara', 'fimenquanto', 'fimprocedimento', 'fimfuncao',
          'fimalgoritmo', 'ate', 'caso', 'outrocaso', 'fimescolha'}
STRAY = {'fimse': 'se', 'senao': 'se', 'fimpara': 'para', 'fimenquanto': 'enquanto',
         'ate': 'repita', 'fimescolha': 'escolha', 'caso': 'escolha', 'outrocaso': 'escolha',
         'fimprocedimento': 'procedimento', 'fimfuncao': 'funcao', 'fimalgoritmo': 'algoritmo'}

TOKEN_RE = re.compile(r'''
    (?P<ws>[ \t\r\f\xa0\ufeff]+)
  | (?P<nl>\n)
  | (?P<comment>//[^\n]*)
  | (?P<bcomment>\{[^}]*\})
  | (?P<num>\d+\.\d+|\d+)
  | (?P<str>"[^"\n]*"|'[^'\n]*')
  | (?P<id>[^\W\d]\w*)
  | (?P<op><-|:=|<>|<=|>=|\.\.|[-+*/\\%^=<>(),:;\[\]])
''', re.X)


def strip_accents(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')


def tokenize(src):
    """Retorna (tokens, nomes). Token = (tipo, valor, linha, texto_original)."""
    toks = []
    names = {}
    line = 1
    pos = 0
    n = len(src)
    while pos < n:
        m = TOKEN_RE.match(src, pos)
        if not m:
            ch = src[pos]
            if ch in '"\'':
                raise VGError('Texto (aspas) não foi fechado na mesma linha', line)
            if ch == '{':
                raise VGError('Comentário de bloco "{" não foi fechado com "}"', line)
            raise VGError('Caractere inesperado: %r' % ch, line)
        kind = m.lastgroup
        text = m.group()
        pos = m.end()
        if kind == 'ws' or kind == 'comment':
            continue
        if kind == 'bcomment':
            line += text.count('\n')
            continue
        if kind == 'nl':
            line += 1
        elif kind == 'num':
            toks.append(('num', float(text) if '.' in text else int(text), line, text))
        elif kind == 'str':
            toks.append(('str', text[1:-1], line, text))
        elif kind == 'id':
            norm = strip_accents(text).lower()
            if norm in KEYWORDS:
                toks.append(('kw', norm, line, text))
            else:
                names.setdefault(norm, text)
                toks.append(('id', norm, line, text))
        else:
            toks.append(('op', text, line, text))
    toks.append(('eof', '', line, ''))
    return toks, names


# ============================================================================
#  3. ANALISADOR SINTÁTICO  (gera uma AST de tuplas)
# ============================================================================
class Program:
    def __init__(self, name, decls, subs, body, end_line, names):
        self.name, self.decls, self.subs, self.body = name, decls, subs, body
        self.end_line, self.names = end_line, names


class Sub:
    def __init__(self, name, raw, params, rtype, decls, body, is_func, line):
        self.name, self.raw, self.params, self.rtype = name, raw, params, rtype
        self.decls, self.body, self.is_func, self.line = decls, body, is_func, line


def desc(tok):
    return 'o fim do arquivo' if tok[0] == 'eof' else '"%s"' % tok[3]


class Parser:
    def __init__(self, toks, names):
        self.t = toks
        self.i = 0
        self.names = names

    # --- utilidades ---------------------------------------------------------
    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else self.t[-1]

    def adv(self):
        tok = self.t[self.i]
        if tok[0] != 'eof':
            self.i += 1
        return tok

    def is_kw(self, *names):
        t = self.peek()
        return t[0] == 'kw' and t[1] in names

    def is_op(self, *ops):
        t = self.peek()
        return t[0] == 'op' and t[1] in ops

    def accept_kw(self, name):
        if self.is_kw(name):
            return self.adv()
        return None

    def err(self, msg, tok=None):
        tok = tok or self.peek()
        raise VGError(msg, tok[2])

    def expect_kw(self, name, msg=None):
        if self.is_kw(name):
            return self.adv()
        self.err(msg or 'Esperado "%s" mas encontrado %s' % (name, desc(self.peek())))

    def expect_op(self, op):
        if self.is_op(op):
            return self.adv()
        self.err('Esperado "%s" mas encontrado %s' % (op, desc(self.peek())))

    def expect_id(self):
        t = self.peek()
        if t[0] != 'id':
            self.err('Esperado um nome (identificador) mas encontrado %s' % desc(t))
        return self.adv()

    # --- programa -----------------------------------------------------------
    def parse_program(self):
        self.expect_kw('algoritmo', 'O programa deve começar com: algoritmo "nome"')
        name = ''
        if self.peek()[0] in ('str', 'id'):
            name = self.adv()[3]
        decls = []
        subs = {}
        while True:
            if self.is_kw('var'):
                self.adv()
                decls += self.parse_var_section()
            elif self.is_kw('const'):
                self.adv()
                decls += self.parse_const_section()
            elif self.is_kw('procedimento', 'funcao'):
                sub = self.parse_sub()
                if sub.name in subs:
                    raise VGError('Subprograma "%s" já foi declarado' % sub.raw, sub.line)
                subs[sub.name] = sub
            else:
                break
        ini = self.expect_kw('inicio', 'Esperado "inicio" mas encontrado %s' % desc(self.peek()))
        body = self.parse_block({'fimalgoritmo'}, ini[2])
        end = self.expect_kw('fimalgoritmo')
        return Program(name, decls, subs, body, end[2], self.names)

    def parse_var_section(self):
        decls = []
        while self.peek()[0] == 'id':
            line = self.peek()[2]
            names = [self.adv()]
            while self.is_op(','):
                self.adv()
                names.append(self.expect_id())
            self.expect_op(':')
            ts = self.parse_type()
            decls.append(('decl', line, [(n[1], n[3]) for n in names], ts))
        return decls

    def parse_const_section(self):
        decls = []
        while self.peek()[0] == 'id' and self.peek(1)[0] == 'op' and self.peek(1)[1] in ('=', '<-'):
            nm = self.adv()
            self.adv()
            e = self.parse_expr()
            decls.append(('const', nm[2], nm[1], nm[3], e))
        return decls

    def parse_type(self):
        t = self.adv()
        if t[0] == 'kw' and t[1] in TYPE_KW:
            return ('scalar', TYPE_KW[t[1]])
        if t[0] == 'kw' and t[1] == 'vetor':
            self.expect_op('[')
            dims = []
            while True:
                lo = self.parse_expr()
                self.expect_op('..')
                hi = self.parse_expr()
                dims.append((lo, hi))
                if self.is_op(','):
                    self.adv()
                    continue
                break
            self.expect_op(']')
            self.expect_kw('de')
            et = self.adv()
            if not (et[0] == 'kw' and et[1] in TYPE_KW):
                self.err('Tipo de elemento do vetor inválido: %s' % desc(et), et)
            return ('array', dims, TYPE_KW[et[1]])
        self.err('Esperado um tipo (inteiro, real, caractere, logico ou vetor) mas encontrado %s' % desc(t), t)

    def parse_sub(self):
        kw = self.adv()
        is_func = kw[1] == 'funcao'
        nm = self.expect_id()
        params = []
        if self.is_op('('):
            self.adv()
            params = self.parse_params()
        rtype = None
        if is_func:
            self.expect_op(':')
            rtype = self.parse_type()
            if rtype[0] != 'scalar':
                self.err('Funções só podem retornar tipos simples', kw)
        decls = []
        while self.is_kw('var', 'const'):
            if self.adv()[1] == 'var':
                decls += self.parse_var_section()
            else:
                decls += self.parse_const_section()
        self.expect_kw('inicio', 'Esperado "inicio" no subprograma "%s" mas encontrado %s'
                       % (nm[3], desc(self.peek())))
        end = 'fimfuncao' if is_func else 'fimprocedimento'
        body = self.parse_block({end}, kw[2])
        self.expect_kw(end)
        return Sub(nm[1], nm[3], params, rtype, decls, body, is_func, kw[2])

    def parse_params(self):
        params = []
        if self.is_op(')'):
            self.adv()
            return params
        while True:
            byref = bool(self.accept_kw('var'))
            names = [self.expect_id()]
            while self.is_op(','):
                self.adv()
                names.append(self.expect_id())
            self.expect_op(':')
            ts = self.parse_type()
            for n in names:
                params.append((n[1], n[3], ts, byref))
            if self.is_op(';', ','):
                self.adv()
                continue
            break
        self.expect_op(')')
        return params

    # --- comandos -----------------------------------------------------------
    def parse_block(self, terms, open_line=None):
        out = []
        need = '" ou "'.join(sorted(terms))
        while True:
            t = self.peek()
            if t[0] == 'eof':
                raise VGError('O arquivo terminou, mas faltou "%s"' % need, open_line or t[2])
            if t[0] == 'kw' and t[1] in terms:
                return out
            if t[0] == 'kw' and t[1] in STRAY and open_line:
                raise VGError('Faltou "%s" para fechar o bloco aberto aqui (encontrado "%s" na linha %d)'
                              % (need, t[3], t[2]), open_line)
            out.append(self.parse_stmt())

    def parse_stmt(self):
        t = self.peek()
        line = t[2]
        if t[0] == 'kw':
            m = getattr(self, 'st_' + t[1], None)
            if m is not None:
                self.adv()
                return m(line)
            if t[1] in STRAY:
                self.err('"%s" sem o comando "%s" correspondente' % (t[3], STRAY[t[1]]))
            self.err('Comando inesperado: "%s"' % t[3])
        if t[0] == 'id':
            return self.st_id(line)
        self.err('Comando inválido: %s' % desc(t))

    def st_id(self, line):
        name = self.adv()
        if self.is_op('('):
            return ('chama', line, name[1], self.parse_args())
        target = ('var', name[1])
        if self.is_op('['):
            target = ('idx', name[1], self.parse_index_list())
        if self.is_op('<-', ':='):
            self.adv()
            return ('assign', line, target, self.parse_expr())
        if self.is_op('='):
            self.err('Para atribuir use "<-" (o sinal "=" serve para comparar)')
        if target[0] == 'var':
            return ('chama', line, name[1], [])
        self.err('Esperado "<-" após o vetor "%s"' % name[3])

    def _write(self, line, nl):
        args = []
        if self.is_op('('):
            self.adv()
            if not self.is_op(')'):
                while True:
                    e = self.parse_expr()
                    w = d = None
                    if self.is_op(':'):
                        self.adv()
                        w = self.parse_expr()
                        if self.is_op(':'):
                            self.adv()
                            d = self.parse_expr()
                    args.append((e, w, d))
                    if self.is_op(','):
                        self.adv()
                        continue
                    break
            self.expect_op(')')
        return ('escreva', line, args, nl)

    def st_escreva(self, line):
        return self._write(line, False)

    def st_escreval(self, line):
        return self._write(line, True)

    def parse_lvalue(self):
        t = self.peek()
        if t[0] != 'id':
            self.err('Esperado o nome de uma variável mas encontrado %s' % desc(t))
        self.adv()
        if self.is_op('['):
            return ('idx', t[1], self.parse_index_list())
        return ('var', t[1])

    def st_leia(self, line):
        self.expect_op('(')
        tg = [self.parse_lvalue()]
        while self.is_op(','):
            self.adv()
            tg.append(self.parse_lvalue())
        self.expect_op(')')
        return ('leia', line, tg)

    def st_se(self, line):
        cond = self.parse_expr()
        self.expect_kw('entao', 'Esperado "entao" depois da condição do "se"')
        a = self.parse_block({'senao', 'fimse'}, line)
        b = []
        if self.accept_kw('senao'):
            b = self.parse_block({'fimse'}, line)
        self.expect_kw('fimse')
        return ('se', line, cond, a, b)

    def st_enquanto(self, line):
        cond = self.parse_expr()
        self.expect_kw('faca', 'Esperado "faca" depois da condição do "enquanto"')
        body = self.parse_block({'fimenquanto'}, line)
        self.expect_kw('fimenquanto')
        return ('enquanto', line, cond, body)

    def st_repita(self, line):
        body = self.parse_block({'ate'}, line)
        t = self.expect_kw('ate')
        cond = self.parse_expr()
        return ('repita', line, body, cond, t[2])

    def st_para(self, line):
        v = self.expect_id()
        if not (self.accept_kw('de') or (self.is_op('<-', ':=') and self.adv())):
            self.err('Esperado "de" depois da variável do "para"')
        start = self.parse_expr()
        self.expect_kw('ate')
        end = self.parse_expr()
        step = None
        if self.accept_kw('passo'):
            step = self.parse_expr()
        self.expect_kw('faca', 'Esperado "faca" no cabeçalho do "para"')
        body = self.parse_block({'fimpara'}, line)
        self.expect_kw('fimpara')
        return ('para', line, v[1], start, end, step, body)

    def st_escolha(self, line):
        e = self.parse_expr()
        cases = []
        default = None
        while True:
            if self.accept_kw('caso'):
                items = []
                while True:
                    a = self.parse_expr()
                    if self.is_op('..') or self.is_kw('ate'):
                        self.adv()
                        items.append(('range', a, self.parse_expr()))
                    else:
                        items.append(('val', a))
                    if self.is_op(','):
                        self.adv()
                        continue
                    break
                cases.append((items, self.parse_block({'caso', 'outrocaso', 'fimescolha'}, line)))
            elif self.accept_kw('outrocaso'):
                default = self.parse_block({'caso', 'outrocaso', 'fimescolha'}, line)
            else:
                break
        self.expect_kw('fimescolha', 'Esperado "caso", "outrocaso" ou "fimescolha" mas encontrado %s'
                       % desc(self.peek()))
        return ('escolha', line, e, cases, default)

    def st_interrompa(self, line):
        return ('interrompa', line)

    def st_retorne(self, line):
        t = self.peek()
        if t[0] != 'eof' and t[2] == line and not (t[0] == 'kw' and t[1] in END_KW):
            return ('retorne', line, self.parse_expr())
        return ('retorne', line, None)

    def st_limpatela(self, line):
        return ('limpatela', line)

    def st_pausa(self, line):
        return ('pausa', line)

    def st_aleatorio(self, line):
        t = self.peek()
        if t[0] == 'id' and t[1] in ('on', 'off'):
            self.adv()
            return ('aleatorio', line, t[1], None, None)
        lo = self.parse_expr()
        hi = None
        if self.is_op(','):
            self.adv()
            hi = self.parse_expr()
        return ('aleatorio', line, 'range', lo, hi)

    def _skip_line(self, line):
        while self.peek()[0] != 'eof' and self.peek()[2] == line:
            self.adv()
        return ('nop', line)

    def st_timer(self, line):
        return self._skip_line(line)

    st_cronometro = st_arquivo = st_debug = st_timer

    # --- expressões ---------------------------------------------------------
    def parse_args(self):
        self.expect_op('(')
        args = []
        if not self.is_op(')'):
            while True:
                args.append(self.parse_expr())
                if self.is_op(','):
                    self.adv()
                    continue
                break
        self.expect_op(')')
        return args

    def parse_index_list(self):
        idx = []
        while self.is_op('['):
            self.adv()
            while True:
                idx.append(self.parse_expr())
                if self.is_op(','):
                    self.adv()
                    continue
                break
            self.expect_op(']')
        return idx

    def parse_expr(self):
        l = self.p_and()
        while self.is_kw('ou', 'xou'):
            op = self.adv()[1]
            l = ('bin', op, l, self.p_and())
        return l

    def p_and(self):
        l = self.p_not()
        while self.is_kw('e'):
            self.adv()
            l = ('bin', 'e', l, self.p_not())
        return l

    def p_not(self):
        if self.is_kw('nao'):
            self.adv()
            return ('un', 'nao', self.p_not())
        return self.p_rel()

    def p_rel(self):
        l = self.p_add()
        while self.is_op('=', '<>', '<', '>', '<=', '>='):
            op = self.adv()[1]
            l = ('bin', op, l, self.p_add())
        return l

    def p_add(self):
        l = self.p_mul()
        while self.is_op('+', '-'):
            op = self.adv()[1]
            l = ('bin', op, l, self.p_mul())
        return l

    def p_mul(self):
        l = self.p_unary()
        while self.is_op('*', '/', '\\', '%') or self.is_kw('div', 'mod'):
            op = self.adv()[1]
            op = {'\\': 'div', '%': 'mod'}.get(op, op)
            l = ('bin', op, l, self.p_unary())
        return l

    def p_unary(self):
        if self.is_op('-'):
            self.adv()
            return ('un', 'neg', self.p_unary())
        if self.is_op('+'):
            self.adv()
            return self.p_unary()
        return self.p_pow()

    def p_pow(self):
        base = self.p_primary()
        if self.is_op('^'):
            self.adv()
            return ('bin', '^', base, self.p_unary())
        return base

    def p_primary(self):
        t = self.adv()
        k = t[0]
        if k == 'num' or k == 'str':
            return ('lit', t[1])
        if k == 'kw' and t[1] == 'verdadeiro':
            return ('lit', True)
        if k == 'kw' and t[1] == 'falso':
            return ('lit', False)
        if k == 'op' and t[1] == '(':
            e = self.parse_expr()
            self.expect_op(')')
            return e
        if k == 'id':
            if self.is_op('('):
                return ('fcall', t[1], self.parse_args())
            if self.is_op('['):
                return ('idx', t[1], self.parse_index_list())
            return ('var', t[1])
        self.err('Expressão inválida: encontrado %s' % desc(t), t)


def parse_source(src):
    toks, names = tokenize(src)
    prog = Parser(toks, names).parse_program()
    check_program(prog)
    return prog


# ============================================================================
#  4. VERIFICAÇÃO ESTÁTICA (identificadores não declarados etc.)
# ============================================================================
def _decl_names(d):
    if d[0] == 'const':
        return [d[2]]
    return [n for n, _ in d[2]]


def check_program(prog):
    names = prog.names
    funcs = prog.subs

    def raw(n):
        return names.get(n, n)

    def expr(n, sc, line):
        k = n[0]
        if k == 'var':
            if n[1] not in sc and n[1] not in ('pi', 'rand'):
                raise VGError('Variável "%s" não foi declarada' % raw(n[1]), line)
        elif k == 'idx':
            if n[1] not in sc:
                raise VGError('Variável "%s" não foi declarada' % raw(n[1]), line)
            for x in n[2]:
                expr(x, sc, line)
        elif k == 'bin':
            expr(n[2], sc, line)
            expr(n[3], sc, line)
        elif k == 'un':
            expr(n[2], sc, line)
        elif k == 'fcall':
            if n[1] not in funcs and n[1] not in BUILTINS and n[1] not in ('rand', 'randi', 'pi'):
                raise VGError('Função "%s" não foi declarada' % raw(n[1]), line)
            if n[1] in funcs and not funcs[n[1]].is_func:
                raise VGError('"%s" é um procedimento e não retorna valor' % raw(n[1]), line)
            for x in n[2]:
                expr(x, sc, line)

    def target(t, sc, line):
        expr(t, sc, line)

    def block(b, sc, in_func):
        for st in b:
            stmt(st, sc, in_func)

    def stmt(st, sc, in_func):
        k, line = st[0], st[1]
        if k == 'assign':
            target(st[2], sc, line)
            expr(st[3], sc, line)
        elif k == 'escreva':
            for e, w, d in st[2]:
                expr(e, sc, line)
                if w is not None:
                    expr(w, sc, line)
                if d is not None:
                    expr(d, sc, line)
        elif k == 'leia':
            for t in st[2]:
                target(t, sc, line)
        elif k == 'se':
            expr(st[2], sc, line)
            block(st[3], sc, in_func)
            block(st[4], sc, in_func)
        elif k == 'enquanto':
            expr(st[2], sc, line)
            block(st[3], sc, in_func)
        elif k == 'repita':
            block(st[2], sc, in_func)
            expr(st[3], sc, st[4])
        elif k == 'para':
            expr(('var', st[2]), sc, line)
            expr(st[3], sc, line)
            expr(st[4], sc, line)
            if st[5] is not None:
                expr(st[5], sc, line)
            block(st[6], sc, in_func)
        elif k == 'escolha':
            expr(st[2], sc, line)
            for items, body in st[3]:
                for it in items:
                    for x in it[1:]:
                        expr(x, sc, line)
                block(body, sc, in_func)
            if st[4] is not None:
                block(st[4], sc, in_func)
        elif k == 'retorne':
            if st[2] is not None:
                if in_func is False:
                    raise VGError('Um procedimento não pode retornar valor', line)
                expr(st[2], sc, line)
        elif k == 'chama':
            if st[2] not in funcs:
                raise VGError('Procedimento "%s" não foi declarado' % raw(st[2]), line)
            for a in st[3]:
                expr(a, sc, line)
        elif k == 'aleatorio':
            for x in (st[3], st[4]):
                if x is not None:
                    expr(x, sc, line)

    gscope = set()
    for d in prog.decls:
        gscope.update(_decl_names(d))
    for sub in funcs.values():
        sc = set(gscope)
        for p in sub.params:
            sc.add(p[0])
        for d in sub.decls:
            sc.update(_decl_names(d))
        block(sub.body, sc, sub.is_func)
    block(prog.body, gscope, None)


# ============================================================================
#  5. VALORES EM TEMPO DE EXECUÇÃO
# ============================================================================
DEFAULTS = {'inteiro': 0, 'real': 0.0, 'caractere': '', 'logico': False}


class Cell:
    __slots__ = ('v', 't')

    def __init__(self, v, t):
        self.v = v
        self.t = t


class Const(Cell):
    __slots__ = ()


class Arr:
    __slots__ = ('name', 'dims', 'data', 't', 'mult')

    def __init__(self, name, dims, t):
        self.name, self.dims, self.t = name, dims, t
        size = 1
        mult = []
        for lo, hi in reversed(dims):
            mult.append(size)
            size *= (hi - lo + 1)
        mult.reverse()
        self.mult = mult
        if size > MAX_ARRAY:
            raise VGError('Vetor grande demais (%d elementos)' % size)
        self.data = [DEFAULTS[t]] * size

    def pos(self, idx):
        if len(idx) != len(self.dims):
            raise VGError('O vetor "%s" tem %d dimensão(ões), mas foram usados %d índice(s)'
                          % (self.name, len(self.dims), len(idx)))
        p = 0
        for i, (lo, hi), m in zip(idx, self.dims, self.mult):
            if i.__class__ is not int:
                raise VGError('O índice do vetor "%s" deve ser inteiro' % self.name)
            if i < lo or i > hi:
                raise VGError('Índice %d fora dos limites [%d..%d] do vetor "%s"' % (i, lo, hi, self.name))
            p += (i - lo) * m
        return p

    def copy(self):
        a = Arr.__new__(Arr)
        a.name, a.dims, a.t, a.mult = self.name, self.dims, self.t, self.mult
        a.data = self.data[:]
        return a


class ElemRef:
    """Referência a um elemento de vetor (passagem por referência / leia)."""
    __slots__ = ('arr', 'pos')

    def __init__(self, arr, pos):
        self.arr, self.pos = arr, pos

    @property
    def t(self):
        return self.arr.t

    @property
    def v(self):
        return self.arr.data[self.pos]

    @v.setter
    def v(self, x):
        self.arr.data[self.pos] = x


def isnum(x):
    c = x.__class__
    return c is int or c is float


def tname(v):
    c = v.__class__
    return {bool: 'lógico', int: 'inteiro', float: 'real', str: 'caractere'}.get(c, '?')


def coerce(t, v):
    c = v.__class__
    if t == 'real':
        if c is float:
            return v
        if c is int:
            return float(v)
    elif t == 'inteiro':
        if c is int:
            return v
        if c is float and not STRICT_TYPES and v.is_integer():
            return int(v)
        if c is float:
            raise VGError('Tipos incompatíveis: um valor real não cabe em variável inteira '
                          '(use "int(...)" ou o operador "div")')
    elif t == 'caractere':
        if c is str:
            return v
    elif t == 'logico':
        if c is bool:
            return v
    raise VGError('Tipos incompatíveis: não é possível guardar um valor %s em uma variável %s'
                  % (tname(v), 'lógica' if t == 'logico' else t))


def fmt(v):
    c = v.__class__
    if c is str:
        return v
    if c is bool:
        return 'VERDADEIRO' if v else 'FALSO'
    if c is int:
        return str(v)
    if v != v or v in (float('inf'), float('-inf')):
        return str(v)
    return format(v, '.15g')


def fmt_out(v, w, d):
    if d is not None and isnum(v):
        s = '%.*f' % (int(d), v)
    else:
        s = fmt(v)
    if w is not None:
        s = s.rjust(int(w))
    return s


def parse_input(text, t):
    s = text.strip()
    if t == 'inteiro':
        return int(s)
    if t == 'real':
        return float(s.replace(',', '.'))
    if t == 'logico':
        low = s.lower()
        if low in ('verdadeiro', 'v', 'true', '1'):
            return True
        if low in ('falso', 'f', 'false', '0'):
            return False
        raise ValueError(s)
    return text


# ----------------------------------------------------------------------------
#  Funções internas
# ----------------------------------------------------------------------------
def _caracpnum(s):
    try:
        return int(s)
    except ValueError:
        return float(s.replace(',', '.'))


def _make_builtins():
    f = {}

    def add(name, types, fn):
        f[name] = (types, fn)
    add('abs', 'n', abs)
    add('arccos', 'n', math.acos)
    add('arcsen', 'n', math.asin)
    add('arctan', 'n', math.atan)
    add('cos', 'n', math.cos)
    add('cosseno', 'n', math.cos)
    add('cotan', 'n', lambda x: 1.0 / math.tan(x))
    add('exp', 'nn', lambda b, e: b ** e)
    add('grauprad', 'n', math.radians)
    add('radpgrau', 'n', math.degrees)
    add('int', 'n', int)
    add('log', 'n', math.log10)
    add('logn', 'n', math.log)
    add('quad', 'n', lambda x: x * x)
    add('raizq', 'n', math.sqrt)
    add('sen', 'n', math.sin)
    add('tan', 'n', math.tan)
    add('compr', 's', len)
    add('copia', 'snn', lambda s, p, n: s[max(int(p), 1) - 1: max(int(p), 1) - 1 + max(int(n), 0)])
    add('maiusc', 's', lambda s: s.upper())
    add('minusc', 's', lambda s: s.lower())
    add('pos', 'ss', lambda sub, s: s.find(sub) + 1)
    add('asc', 's', lambda s: ord(s[0]))
    add('carac', 'n', lambda n: chr(int(n)))
    add('numpcarac', 'n', fmt)
    add('caracpnum', 's', _caracpnum)
    return f


BUILTINS = _make_builtins()


# ============================================================================
#  6. INTERPRETADOR  (cada comando é um gerador que "cede" um passo)
# ============================================================================
STEP = ('step',)


class Interpreter:
    def __init__(self, prog, seed=None):
        self.prog = prog
        self.funcs = prog.subs
        self.disp = dict(prog.names)
        self.genv = {}
        self.frames = []          # (nome, env, linha_da_chamada)
        self.line = 1
        self.chunks = []
        self.outlen = 0
        self.sink = None          # se definido, a saída vai direto para ele (modo terminal)
        self.echo_input = True
        self.rng = random.Random(seed)
        self.aleat = False
        self.arange = (0, 100)
        self._ng = {}
        self.X = {
            'assign': self.x_assign, 'escreva': self.x_escreva, 'leia': self.x_leia,
            'se': self.x_se, 'enquanto': self.x_enquanto, 'repita': self.x_repita,
            'para': self.x_para, 'escolha': self.x_escolha, 'interrompa': self.x_interrompa,
            'retorne': self.x_retorne, 'chama': self.x_chama, 'limpatela': self.x_limpatela,
            'pausa': self.x_pausa, 'aleatorio': self.x_aleatorio, 'nop': self.x_nop,
        }

    # --- saída --------------------------------------------------------------
    def out(self, s):
        if not s:
            return
        if self.sink is not None:
            self.sink(s)
            return
        self.chunks.append(s)
        self.outlen += len(s)
        if self.outlen > MAX_OUT:
            raise VGError('Saída muito extensa (talvez um laço infinito com "escreva")')

    def text(self, upto=None):
        t = ''.join(self.chunks)
        if len(self.chunks) > 1:
            self.chunks = [t]
        return t if upto is None else t[:upto]

    # --- ambiente -----------------------------------------------------------
    def lookup(self, name, env):
        c = env.get(name)
        if c is None:
            c = self.genv.get(name)
            if c is None:
                raise VGError('Variável "%s" não foi declarada' % self.disp.get(name, name))
        return c

    def declare(self, d, env):
        if d[0] == 'const':
            _, line, name, raw, e = d
            self.line = line
            v = self.ev(e, env)
            if name in env:
                raise VGError('"%s" já foi declarado' % raw, line)
            env[name] = Const(v, {bool: 'logico', int: 'inteiro', float: 'real', str: 'caractere'}[v.__class__])
            self.disp.setdefault(name, raw)
            return
        _, line, names, ts = d
        self.line = line
        for nm, raw in names:
            if nm in env:
                raise VGError('Variável "%s" já foi declarada' % raw, line)
            if ts[0] == 'scalar':
                env[nm] = Cell(DEFAULTS[ts[1]], ts[1])
            else:
                dims = []
                for lo, hi in ts[1]:
                    a, b = self.ev(lo, env), self.ev(hi, env)
                    if a.__class__ is not int or b.__class__ is not int:
                        raise VGError('Os limites do vetor "%s" devem ser inteiros' % raw, line)
                    if a > b:
                        raise VGError('Limites inválidos no vetor "%s": [%d..%d]' % (raw, a, b), line)
                    dims.append((a, b))
                env[nm] = Arr(raw, dims, ts[2])
            self.disp.setdefault(nm, raw)

    # --- verificação de chamadas de usuário dentro de expressões -------------
    def ng(self, n):
        r = self._ng.get(id(n))
        if r is None:
            k = n[0]
            if k == 'bin':
                r = self.ng(n[2]) or self.ng(n[3])
            elif k == 'un':
                r = self.ng(n[2])
            elif k == 'idx':
                r = any(self.ng(x) for x in n[2])
            elif k == 'fcall':
                r = n[1] in self.funcs or any(self.ng(x) for x in n[2])
            else:
                r = False
            self._ng[id(n)] = r
        return r

    # --- operadores ---------------------------------------------------------
    def bad(self, op, a, b):
        return VGError('O operador "%s" não pode ser usado entre %s e %s' % (op, tname(a), tname(b)))

    def chkbool(self, v, op):
        if v.__class__ is not bool:
            raise VGError('O operador "%s" exige valores lógicos, mas recebeu %s' % (op, tname(v)))

    def unop(self, op, v):
        if op == 'neg':
            if not isnum(v):
                raise VGError('O sinal "-" exige um número, mas recebeu %s' % tname(v))
            return -v
        self.chkbool(v, 'nao')
        return not v

    def binop(self, op, a, b):
        ca, cb = a.__class__, b.__class__
        na = ca is int or ca is float
        nb = cb is int or cb is float
        if op == '+':
            if na and nb:
                return a + b
            if ca is str and cb is str:
                return a + b
            raise self.bad(op, a, b)
        if op == '-':
            if na and nb:
                return a - b
            raise self.bad(op, a, b)
        if op == '*':
            if na and nb:
                return a * b
            raise self.bad(op, a, b)
        if op == '/':
            if not (na and nb):
                raise self.bad(op, a, b)
            if b == 0:
                raise VGError('Divisão por zero')
            return a / b
        if op == 'div' or op == 'mod':
            if not (na and nb):
                raise self.bad(op, a, b)
            a, b = int(a), int(b)
            if b == 0:
                raise VGError('Divisão por zero')
            q = abs(a) // abs(b)
            if (a < 0) != (b < 0):
                q = -q
            return q if op == 'div' else a - q * b
        if op == '^':
            if not (na and nb):
                raise self.bad(op, a, b)
            try:
                r = a ** b
            except ZeroDivisionError:
                raise VGError('Divisão por zero (zero elevado a expoente negativo)')
            except OverflowError:
                raise VGError('Resultado numérico grande demais')
            if r.__class__ is complex:
                raise VGError('Potência com resultado complexo')
            return r
        if op == '=' or op == '<>':
            if (na and nb) or ca is cb:
                r = (a == b)
            else:
                raise self.bad(op, a, b)
            return r if op == '=' else not r
        if op in ('<', '>', '<=', '>='):
            if not ((na and nb) or (ca is str and cb is str)):
                raise self.bad(op, a, b)
            if op == '<':
                return a < b
            if op == '>':
                return a > b
            return a <= b if op == '<=' else a >= b
        if op == 'xou':
            self.chkbool(a, op)
            self.chkbool(b, op)
            return a != b
        if op == 'e' or op == 'ou':
            self.chkbool(a, op)
            self.chkbool(b, op)
            return (a and b) if op == 'e' else (a or b)
        raise VGError('Operador desconhecido: %s' % op)

    # --- funções internas ---------------------------------------------------
    def builtin(self, name, args):
        if name == 'pi':
            return math.pi
        if name == 'rand':
            return self.rng.random()
        if name == 'randi':
            if len(args) != 1 or args[0].__class__ is not int or args[0] <= 0:
                raise VGError('randi(n) exige um inteiro positivo')
            return self.rng.randrange(args[0])
        spec = BUILTINS.get(name)
        if spec is None:
            raise VGError('Função "%s" não foi declarada' % self.disp.get(name, name))
        types, fn = spec
        if len(args) != len(types):
            raise VGError('A função "%s" espera %d argumento(s), mas recebeu %d' % (name, len(types), len(args)))
        for a, t in zip(args, types):
            if (t == 'n' and not isnum(a)) or (t == 's' and a.__class__ is not str):
                raise VGError('Argumento inválido para "%s": esperado %s, recebido %s'
                              % (name, 'número' if t == 'n' else 'texto', tname(a)))
        try:
            return fn(*args)
        except (ValueError, OverflowError, ZeroDivisionError, TypeError, IndexError):
            raise VGError('Argumento fora do domínio da função "%s"' % name)

    # --- expressões sem chamadas de usuário (rápido) -------------------------
    def ev(self, n, env):
        k = n[0]
        if k == 'lit':
            return n[1]
        if k == 'var':
            c = env.get(n[1])
            if c is None:
                c = self.genv.get(n[1])
                if c is None:
                    if n[1] in ('pi', 'rand'):
                        return self.builtin(n[1], [])
                    raise VGError('Variável "%s" não foi declarada' % self.disp.get(n[1], n[1]))
            if c.__class__ is Arr:
                raise VGError('"%s" é um vetor: informe o índice, por exemplo %s[1]' % (c.name, c.name))
            return c.v
        if k == 'bin':
            op = n[1]
            a = self.ev(n[2], env)
            if op == 'e' or op == 'ou':
                self.chkbool(a, op)
                if (op == 'e') != a:
                    return a
                b = self.ev(n[3], env)
                self.chkbool(b, op)
                return b
            return self.binop(op, a, self.ev(n[3], env))
        if k == 'idx':
            c = self.lookup(n[1], env)
            if c.__class__ is not Arr:
                raise VGError('"%s" não é um vetor' % self.disp.get(n[1], n[1]))
            return c.data[c.pos([self.ev(x, env) for x in n[2]])]
        if k == 'un':
            return self.unop(n[1], self.ev(n[2], env))
        if k == 'fcall':
            if n[1] in self.funcs:
                raise VGError('Chamada de função de usuário em contexto inválido')
            return self.builtin(n[1], [self.ev(x, env) for x in n[2]])
        raise VGError('Expressão inválida')

    # --- expressões com chamadas de usuário (gerador) -------------------------
    def evg(self, n, env):
        if not self.ng(n):
            return self.ev(n, env)
        k = n[0]
        if k == 'fcall':
            sub = self.funcs.get(n[1])
            if sub is not None:
                return (yield from self.call_user(sub, n[2], env, True))
            args = []
            for x in n[2]:
                args.append((yield from self.evg(x, env)))
            return self.builtin(n[1], args)
        if k == 'bin':
            op = n[1]
            a = yield from self.evg(n[2], env)
            if op == 'e' or op == 'ou':
                self.chkbool(a, op)
                if (op == 'e') != a:
                    return a
                b = yield from self.evg(n[3], env)
                self.chkbool(b, op)
                return b
            b = yield from self.evg(n[3], env)
            return self.binop(op, a, b)
        if k == 'un':
            v = yield from self.evg(n[2], env)
            return self.unop(n[1], v)
        if k == 'idx':
            c = self.lookup(n[1], env)
            if c.__class__ is not Arr:
                raise VGError('"%s" não é um vetor' % self.disp.get(n[1], n[1]))
            idx = []
            for x in n[2]:
                idx.append((yield from self.evg(x, env)))
            return c.data[c.pos(idx)]
        return self.ev(n, env)

    # --- execução -----------------------------------------------------------
    def execute(self):
        prog = self.prog
        for d in prog.decls:
            self.declare(d, self.genv)
        try:
            yield from self.run_block(prog.body, self.genv)
        except _Return:
            pass
        except _Break:
            raise VGError('"interrompa" usado fora de um laço', self.line)
        self.line = prog.end_line

    def run_block(self, block, env):
        X = self.X
        for st in block:
            self.line = st[1]
            yield STEP
            yield from X[st[0]](st, env)

    def resolve(self, tgt, env):
        c = self.lookup(tgt[1], env)
        name = self.disp.get(tgt[1], tgt[1])
        if tgt[0] == 'var':
            if c.__class__ is Arr:
                raise VGError('"%s" é um vetor: informe o índice' % name)
            return c
        if c.__class__ is not Arr:
            raise VGError('"%s" não é um vetor' % name)
        idx = []
        for x in tgt[2]:
            idx.append((yield from self.evg(x, env)))
        return ElemRef(c, c.pos(idx))

    def x_nop(self, st, env):
        return
        yield

    def x_assign(self, st, env):
        v = yield from self.evg(st[3], env)
        ref = yield from self.resolve(st[2], env)
        if ref.__class__ is Const:
            raise VGError('"%s" é uma constante e não pode ser alterada' % self.disp.get(st[2][1], st[2][1]))
        ref.v = coerce(ref.t, v)

    def x_escreva(self, st, env):
        parts = []
        for e, w, d in st[2]:
            v = yield from self.evg(e, env)
            W = D = None
            if w is not None:
                W = yield from self.evg(w, env)
            if d is not None:
                D = yield from self.evg(d, env)
            if (W is not None and W.__class__ is not int) or (D is not None and D.__class__ is not int):
                raise VGError('A largura e as casas decimais do "escreva" devem ser inteiras')
            parts.append(fmt_out(v, W, D))
        self.out(''.join(parts) + ('\n' if st[3] else ''))

    def x_leia(self, st, env):
        for tgt in st[2]:
            ref = yield from self.resolve(tgt, env)
            if ref.__class__ is Const:
                raise VGError('Não é possível ler um valor para uma constante')
            t = ref.t
            label = self.disp.get(tgt[1], tgt[1])
            while True:
                if self.aleat and t in ('inteiro', 'real'):
                    lo, hi = self.arange
                    text = str(self.rng.randint(lo, hi)) if t == 'inteiro' else '%.2f' % self.rng.uniform(lo, hi)
                else:
                    text = yield ('input', label, t)
                if self.echo_input:
                    self.out(text + '\n')
                try:
                    v = parse_input(text, t)
                except ValueError:
                    self.out('Valor inválido para o tipo %s. Tente novamente.\n' % t)
                    continue
                ref.v = v
                break

    def _cond(self, c, what):
        if c.__class__ is not bool:
            raise VGError('A condição do "%s" deve ser lógica, mas é %s' % (what, tname(c)))

    def x_se(self, st, env):
        c = yield from self.evg(st[2], env)
        self._cond(c, 'se')
        yield from self.run_block(st[3] if c else st[4], env)

    def x_enquanto(self, st, env):
        while True:
            c = yield from self.evg(st[2], env)
            self._cond(c, 'enquanto')
            if not c:
                return
            try:
                yield from self.run_block(st[3], env)
            except _Break:
                return
            self.line = st[1]
            yield STEP

    def x_repita(self, st, env):
        while True:
            try:
                yield from self.run_block(st[2], env)
            except _Break:
                return
            self.line = st[4]
            yield STEP
            c = yield from self.evg(st[3], env)
            self._cond(c, 'ate')
            if c:
                return

    def x_para(self, st, env):
        _, line, name, e1, e2, e3, body = st
        c = self.lookup(name, env)
        if c.__class__ is Arr or c.__class__ is Const:
            raise VGError('A variável de controle do "para" deve ser uma variável simples')
        a = yield from self.evg(e1, env)
        b = yield from self.evg(e2, env)
        step = 1
        if e3 is not None:
            step = yield from self.evg(e3, env)
        if not (isnum(a) and isnum(b) and isnum(step)):
            raise VGError('Os limites e o passo do "para" devem ser numéricos')
        if step == 0:
            raise VGError('O passo do "para" não pode ser zero')
        i = a
        while (i <= b) if step > 0 else (i >= b):
            c.v = coerce(c.t, i)
            try:
                yield from self.run_block(body, env)
            except _Break:
                return
            i += step
            c.v = coerce(c.t, i)
            self.line = line
            yield STEP

    def x_escolha(self, st, env):
        _, line, e, cases, default = st
        v = yield from self.evg(e, env)
        for items, body in cases:
            hit = False
            for it in items:
                if it[0] == 'val':
                    w = yield from self.evg(it[1], env)
                    hit = self.binop('=', v, w)
                else:
                    lo = yield from self.evg(it[1], env)
                    hi = yield from self.evg(it[2], env)
                    hit = self.binop('>=', v, lo) and self.binop('<=', v, hi)
                if hit:
                    break
            if hit:
                yield from self.run_block(body, env)
                return
        if default is not None:
            yield from self.run_block(default, env)

    def x_interrompa(self, st, env):
        raise _Break()
        yield

    def x_retorne(self, st, env):
        v = None
        if st[2] is not None:
            v = yield from self.evg(st[2], env)
        raise _Return(v)

    def x_limpatela(self, st, env):
        self.out('\f')
        return
        yield

    def x_pausa(self, st, env):
        yield ('pause',)

    def x_aleatorio(self, st, env):
        _, line, mode, lo, hi = st
        if mode == 'on':
            self.aleat = True
        elif mode == 'off':
            self.aleat = False
        else:
            a = yield from self.evg(lo, env)
            b = (yield from self.evg(hi, env)) if hi is not None else None
            if b is None:
                a, b = 0, a
            if not (isnum(a) and isnum(b)):
                raise VGError('Os limites do "aleatorio" devem ser numéricos')
            self.arange = (int(min(a, b)), int(max(a, b)))
            self.aleat = True

    def x_chama(self, st, env):
        _, line, name, args = st
        sub = self.funcs.get(name)
        if sub is None:
            raise VGError('Procedimento "%s" não foi declarado' % self.disp.get(name, name))
        yield from self.call_user(sub, args, env, False)

    # --- chamada de subprogramas ------------------------------------------------
    def call_user(self, sub, argnodes, env, want_value=False):
        if want_value and not sub.is_func:
            raise VGError('"%s" é um procedimento e não retorna valor' % sub.raw)
        if len(argnodes) != len(sub.params):
            raise VGError('"%s" espera %d argumento(s), mas recebeu %d'
                          % (sub.raw, len(sub.params), len(argnodes)))
        if len(self.frames) >= MAX_DEPTH:
            raise VGError('Estouro de pilha: recursão profunda demais (mais de %d chamadas)' % MAX_DEPTH)
        caller_line = self.line
        local = {}
        for (pn, praw, ts, byref), an in zip(sub.params, argnodes):
            self.disp.setdefault(pn, praw)
            if ts[0] == 'array':
                if an[0] != 'var':
                    raise VGError('O argumento "%s" deve ser o nome de um vetor' % praw)
                c = self.lookup(an[1], env)
                if c.__class__ is not Arr:
                    raise VGError('O argumento "%s" deve ser um vetor' % praw)
                if c.t != ts[2] or len(c.dims) != len(ts[1]):
                    raise VGError('O vetor passado para "%s" tem tipo/dimensões incompatíveis' % praw)
                local[pn] = c if byref else c.copy()
            elif byref:
                if an[0] not in ('var', 'idx'):
                    raise VGError('O argumento de "%s" (passagem por referência) deve ser uma variável' % praw)
                ref = yield from self.resolve(an, env)
                if ref.__class__ is Const:
                    raise VGError('Uma constante não pode ser passada por referência')
                if ref.t != ts[1]:
                    raise VGError('Tipos incompatíveis na passagem por referência de "%s": esperado %s, recebido %s'
                                  % (praw, ts[1], ref.t))
                local[pn] = ref
            else:
                v = yield from self.evg(an, env)
                local[pn] = Cell(coerce(ts[1], v), ts[1])
        for d in sub.decls:
            self.declare(d, local)
        self.frames.append((sub.raw + '()', local, caller_line))
        result = None
        try:
            yield from self.run_block(sub.body, local)
        except _Return as r:
            result = r.value
        except _Break:
            raise VGError('"interrompa" usado fora de um laço', self.line)
        except VGError as e:
            if e.line is None:
                e.line = self.line
            raise
        self.frames.pop()
        self.line = caller_line
        if sub.is_func:
            if result is None:
                raise VGError('A função "%s" terminou sem executar "retorne <valor>"' % sub.raw)
            return coerce(sub.rtype[1], result)
        return None


# ============================================================================
#  7. SESSÃO DE DEPURAÇÃO  (histórico gravado = "voltar no tempo")
# ============================================================================
def snap_env(env):
    d = {}
    w = 0
    for k, c in env.items():
        if c.__class__ is Arr:
            d[k] = (c.t, c.data[:], c.dims)
            w += len(c.data)
        else:
            t = c.t
            if c.__class__ is Const:
                t = 'const ' + t
            d[k] = (t, c.v, None)
    return d, w


class Session:
    """Executa o programa passo a passo e grava cada estado.

    hist[i] = (linha_a_executar, tamanho_da_saida, [(escopo, {var: (tipo, valor, dims)}, linha_chamada)])
    """

    def __init__(self, source, max_hist=MAX_HISTORY, seed=None):
        self.source = source
        self.prog = parse_source(source)          # pode lançar VGError (sintaxe)
        self.it = Interpreter(self.prog, seed)
        self.gen = self.it.execute()
        self.hist = []
        self.weights = []
        self.total = 0
        self.base = 0
        self.pos = -1
        self.max_hist = max_hist
        self.status = 'ready'                     # ready | input | pause | done | error
        self.pending = None
        self.error = None

    # --- estado -------------------------------------------------------------
    @property
    def last(self):
        return self.base + len(self.hist) - 1

    @property
    def at_end(self):
        return self.pos >= self.last

    @property
    def waiting(self):
        return self.at_end and self.status in ('input', 'pause')

    @property
    def finished(self):
        return self.at_end and self.status in ('done', 'error')

    def current(self):
        return self.hist[self.pos - self.base]

    def previous(self):
        i = self.pos - self.base - 1
        return self.hist[i] if i >= 0 else None

    def _record(self):
        it = self.it
        g, w = snap_env(it.genv)
        frames = [('Global', g, 0)]
        for name, env, cl in it.frames:
            d, w2 = snap_env(env)
            w += w2
            frames.append((name, d, cl))
        w += 1 + 4 * len(frames)
        self.hist.append((it.line, it.outlen, frames))
        self.weights.append(w)
        self.total += w
        self.pos = self.last
        if len(self.hist) > self.max_hist * 1.1 or self.total > MAX_WEIGHT * 1.1:
            n = len(self.hist)
            tot = self.total
            drop = 0
            while drop < n - 2 and (n - drop > self.max_hist * 0.9 or tot > MAX_WEIGHT * 0.9):
                tot -= self.weights[drop]
                drop += 1
            del self.hist[:drop]
            del self.weights[:drop]
            self.base += drop
            self.total = tot

    def _fail(self, e):
        it = self.it
        line = e.line or it.line
        it.line = line
        msg = '\n*** Erro de execução (linha %s): %s ***\n' % (line, e.msg)
        it.chunks.append(msg)
        it.outlen += len(msg)
        self.status = 'error'
        self.error = (line, e.msg)
        self._record()
        return 'error'

    def _resume(self, value):
        try:
            r = self.gen.send(value)
        except StopIteration:
            self.status = 'done'
            self._record()
            return 'done'
        except VGError as e:
            return self._fail(e)
        except RecursionError:
            return self._fail(VGError('Estouro de pilha: recursão profunda demais'))
        except Exception as e:  # erro interno do interpretador
            return self._fail(VGError('Erro interno: %s: %s' % (e.__class__.__name__, e)))
        if r[0] == 'step':
            self.status = 'ready'
            self._record()
            return 'step'
        self.status = r[0]                        # 'input' ou 'pause'
        self.pending = r
        return r[0]

    # --- navegação -----------------------------------------------------------
    def forward(self):
        """Avança um passo (usa o histórico se estiver no passado)."""
        if not self.at_end:
            self.pos += 1
            return 'step'
        if self.status in ('done', 'error', 'input', 'pause'):
            return self.status
        return self._resume(None)

    def back(self):
        if self.pos > self.base:
            self.pos -= 1
            return True
        return False

    def provide(self, text):
        """Responde a um leia (ou continua uma pausa)."""
        if self.status not in ('input', 'pause') or not self.at_end:
            return self.status
        self.status = 'ready'
        return self._resume(text)


# ============================================================================
#  8. APRESENTAÇÃO DE VALORES (variáveis)
# ============================================================================
def fmt_arr(data, dims, t):
    q = (lambda x: '"%s"' % x) if t == 'caractere' else fmt
    if len(data) > 2000:
        return '[%d elementos] [' % len(data) + ', '.join(q(x) for x in data[:30]) + ', …]'
    mult = []
    size = 1
    for lo, hi in reversed(dims):
        mult.append(size)
        size *= (hi - lo + 1)
    mult.reverse()

    def rec(level, off):
        n = dims[level][1] - dims[level][0] + 1
        if level == len(dims) - 1:
            return '[' + ', '.join(q(x) for x in data[off:off + n]) + ']'
        return '[' + ', '.join(rec(level + 1, off + i * mult[level]) for i in range(n)) + ']'
    s = rec(0, 0)
    return s if len(s) < 700 else s[:700] + '…'


def show_val(t, v, dims):
    if dims is not None:
        return fmt_arr(v, dims, t)
    if t.endswith('caractere'):
        return '"%s"' % v
    return fmt(v)


def type_str(t, dims):
    if dims is None:
        return t
    return 'vetor[%s] de %s' % (','.join('%d..%d' % d for d in dims), t)


# ============================================================================
#  9. ARQUIVOS E TERMINAL
# ============================================================================
def read_source(path):
    with open(path, 'rb') as f:
        raw = f.read()
    for enc in ('utf-8-sig', 'cp1252', 'latin-1'):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    crlf = b'\r\n' in raw
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    return text, ('utf-8' if enc == 'utf-8-sig' else enc), crlf


def run_plain(src, seed=None):
    """Executa direto no terminal (sem gravar histórico)."""
    try:
        prog = parse_source(src)
    except VGError as e:
        sys.stderr.write('Erro de sintaxe (linha %s): %s\n' % (e.line, e.msg))
        return 2
    it = Interpreter(prog, seed)
    it.echo_input = not sys.stdin.isatty()

    def sink(s):
        if '\f' in s:
            s = s.rsplit('\f', 1)[1]
            if sys.stdout.isatty():
                sys.stdout.write('\033[2J\033[H')
        sys.stdout.write(s)
    it.sink = sink
    gen = it.execute()
    val = None
    last = time.time()
    try:
        while True:
            r = gen.send(val)
            val = None
            if r[0] == 'input':
                sys.stdout.flush()
                try:
                    val = input()
                except EOFError:
                    sys.stderr.write('\n[fim da entrada: o programa pediu um valor, mas não há mais dados]\n')
                    return 1
            elif r[0] == 'pause':
                sys.stdout.flush()
                try:
                    input('[pausa] pressione Enter para continuar...')
                except EOFError:
                    pass
                val = ''
            elif time.time() - last > 0.2:
                sys.stdout.flush()
                last = time.time()
    except StopIteration:
        sys.stdout.flush()
        return 0
    except VGError as e:
        sys.stdout.flush()
        sys.stderr.write('\n*** Erro de execução (linha %s): %s ***\n' % (e.line or it.line, e.msg))
        return 1
    except RecursionError:
        sys.stderr.write('\n*** Estouro de pilha: recursão profunda demais ***\n')
        return 1
    except KeyboardInterrupt:
        sys.stderr.write('\n[interrompido]\n')
        return 130


def cli_debug(src, seed=None):
    """Depurador no terminal: Enter = passo, b = voltar."""
    try:
        s = Session(src, seed=seed)
    except VGError as e:
        sys.stderr.write('Erro de sintaxe (linha %s): %s\n' % (e.line, e.msg))
        return 2
    s.it.echo_input = False
    lines = src.split('\n')
    s.forward()
    print('[Enter]=passo  b=voltar  c=executar até o fim  v=variáveis  s=saída  q=sair')
    shown = 0
    while True:
        line, outlen, frames = s.current()
        if outlen > shown:
            sys.stdout.write(s.it.text(outlen)[shown:].replace('\f', ''))
        shown = outlen
        code = lines[line - 1].strip() if line and 0 < line <= len(lines) else ''
        resumo = []
        for name, env, _ in frames:
            vals = ', '.join('%s=%s' % (s.it.disp.get(k, k), show_val(*v)) for k, v in env.items())
            resumo.append('%s{%s}' % (name, vals))
        print('\n--- passo %d/%d | linha %s: %s | %s' % (s.pos + 1, s.last + 1, line, code, ' > '.join(resumo)))
        if s.waiting and s.status == 'input':
            try:
                text = input('leia(%s) > ' % s.pending[1])
            except EOFError:
                return 1
            s.provide(text)
            continue
        if s.finished:
            print('(programa %s)' % ('terminou' if s.status == 'done' else 'parou por erro'))
        try:
            cmd = input('> ').strip().lower()
        except EOFError:
            return 0
        if cmd == 'q':
            return 0
        if cmd == 'b':
            if not s.back():
                print('(já está no primeiro passo gravado)')
        elif cmd == 'c':
            while not s.finished and not s.waiting:
                s.forward()
        elif cmd == 'v':
            for name, env, _ in frames:
                print(name)
                for k, v in env.items():
                    print('   %s : %s = %s' % (s.it.disp.get(k, k), type_str(v[0], v[2]), show_val(*v)))
        elif cmd == 's':
            print(s.it.text(outlen).split('\f')[-1])
        else:
            s.forward()


# ============================================================================
#  10. EXEMPLOS
# ============================================================================
EXEMPLOS = {
    '1. Entrada, saída e condicional': '''algoritmo "ola"
// Entrada/saída e se/senao
var
   nome: caractere
   idade: inteiro
   altura: real
inicio
   escreva("Qual é o seu nome? ")
   leia(nome)
   escreva("Idade: ")
   leia(idade)
   escreva("Altura em metros: ")
   leia(altura)
   escreval("Olá, ", nome, "!")
   se idade >= 18 entao
      escreval("Você é maior de idade.")
   senao
      escreval("Você é menor de idade.")
   fimse
   escreval("Altura: ", altura:6:2, " m")
   escreval("Daqui a 10 anos você terá ", idade + 10, " anos.")
fimalgoritmo
''',
    '2. Repetições (para, enquanto, repita)': '''algoritmo "repeticoes"
var
   i, soma, n: inteiro
inicio
   // PARA com passo
   para i de 1 ate 10 passo 3 faca
      escreval("para: ", i)
   fimpara
   // ENQUANTO
   n <- 5
   soma <- 0
   enquanto n > 0 faca
      soma <- soma + n
      n <- n - 1
   fimenquanto
   escreval("5+4+3+2+1 = ", soma)
   // REPITA ... ATE (com interrompa)
   i <- 0
   repita
      i <- i + 1
      se i = 4 entao
         interrompa
      fimse
      escreval("repita: ", i)
   ate i >= 10
   escreval("Saiu com i = ", i)
fimalgoritmo
''',
    '3. Funções e procedimentos (recursão)': '''algoritmo "subprogramas"
var
   a, b, n: inteiro

funcao fatorial(x: inteiro): inteiro
inicio
   se x <= 1 entao
      retorne 1
   fimse
   retorne x * fatorial(x - 1)
fimfuncao

funcao fib(x: inteiro): inteiro
inicio
   se x < 2 entao
      retorne x
   fimse
   retorne fib(x - 1) + fib(x - 2)
fimfuncao

procedimento troca(var x, y: inteiro)
var
   t: inteiro
inicio
   t <- x
   x <- y
   y <- t
fimprocedimento

inicio
   a <- 3
   b <- 8
   escreval("Antes:  a=", a, " b=", b)
   troca(a, b)
   escreval("Depois: a=", a, " b=", b)
   para n de 1 ate 6 faca
      escreval(n, "! = ", fatorial(n), "   fib(", n, ") = ", fib(n))
   fimpara
fimalgoritmo
''',
    '4. Vetores e ordenação (bolha)': '''algoritmo "bolha"
const TAM = 6
var
   v: vetor [1..TAM] de inteiro
   i, j, aux: inteiro
   m: vetor [1..2, 1..3] de real

procedimento mostra(x: vetor [1..TAM] de inteiro)
var
   k: inteiro
inicio
   para k de 1 ate TAM faca
      escreva(x[k]:4)
   fimpara
   escreval("")
fimprocedimento

inicio
   v[1] <- 42
   v[2] <- 7
   v[3] <- 19
   v[4] <- 3
   v[5] <- 25
   v[6] <- 11
   escreva("Original: ")
   mostra(v)
   para i de 1 ate TAM - 1 faca
      para j de 1 ate TAM - i faca
         se v[j] > v[j + 1] entao
            aux <- v[j]
            v[j] <- v[j + 1]
            v[j + 1] <- aux
         fimse
      fimpara
   fimpara
   escreva("Ordenado: ")
   mostra(v)
   // matriz 2x3
   para i de 1 ate 2 faca
      para j de 1 ate 3 faca
         m[i, j] <- i * j / 2
      fimpara
   fimpara
   escreval("m[2,3] = ", m[2, 3]:5:2)
fimalgoritmo
''',
    '5. Menu (escolha/caso e logico)': '''algoritmo "menu"
var
   op: inteiro
   a, b: real
   continua: logico
inicio
   continua <- verdadeiro
   enquanto continua faca
      escreval("1 - Somar | 2 - Dividir | 3 - Classificar nota | 0 - Sair")
      escreva("Opção: ")
      leia(op)
      escolha op
         caso 1
            escreva("Dois números: ")
            leia(a, b)
            escreval("Soma = ", a + b)
         caso 2
            escreva("Dois números: ")
            leia(a, b)
            se b = 0 entao
               escreval("Não existe divisão por zero!")
            senao
               escreval("Divisão = ", a / b:0:3)
            fimse
         caso 3
            escreva("Nota (0 a 10): ")
            leia(a)
            escolha int(a)
               caso 9, 10
                  escreval("Excelente")
               caso 7 ate 8
                  escreval("Bom")
               caso 5, 6
                  escreval("Regular")
               outrocaso
                  escreval("Insuficiente")
            fimescolha
         caso 0
            continua <- falso
         outrocaso
            escreval("Opção inválida!")
      fimescolha
   fimenquanto
   escreval("Até logo!")
fimalgoritmo
''',
}


# ============================================================================
#  11. INTERFACE GRÁFICA (tkinter)
# ============================================================================
BLOCK_RE = re.compile(r'//[^\n]*|\{[^}]*\}|"[^"\n]*"|\'[^\'\n]*\'')   # acha { ... } sem confundir com // e textos
HL_RE = re.compile(r'(?P<com>//.*)|(?P<str>"[^"]*"|' + r"'[^']*')" +
                   r'|(?P<num>\b\d+(?:\.\d+)?\b)|(?P<id>[^\W\d]\w*)')


class App:
    def __init__(self, root, path=None, mode='auto'):
        self.root = root
        root.title('VisuAlg.py')
        self.mode = mode
        self.mobile = want_mobile(mode)
        # fator de escala da tela (celulares têm dpi alto: ~4x no Pydroid)
        try:
            self.sc = max(1.0, root.winfo_fpixels('1i') / 96.0)
        except Exception:
            self.sc = 1.0
        self.font_size = self._default_font_size()
        self.ui_mode = tk.StringVar(root, value=mode)
        self.speed = tk.IntVar(root, value=0)
        self.theme = load_prefs().get('tema')
        if self.theme not in TEMAS:
            self.theme = 'claro'
        self.theme_var = tk.StringVar(root, value=self.theme)
        self._theme0 = None          # tema do ttk antes de ligar o preto e branco
        try:
            self._root_bg0 = root.cget('background')
        except Exception:
            self._root_bg0 = None
        self.side = None             # painel lateral (só existe na interface de celular)
        self._input_open = False
        self._set_geometry()
        self.path = None
        self.encoding = 'utf-8'
        self.crlf = False
        self.dirty = False
        self.sess = None
        self.running = False
        self.after_id = None
        self.hl_job = None
        self.resume_after_input = False
        self.bps = set()
        self._gut_key = None
        self.console_text = ''
        self._cut = 0               # início do texto que já foi limpo com o botão Limpar
        self._build_menu()
        self._build_ui()
        self._bind_keys()
        if path:
            self.load_path(path)
        else:
            self.set_source(EXEMPLOS['1. Entrada, saída e condicional'])
        self.update_buttons()
        self.set_status('Pronto. F10 = passo, Shift+F10 = voltar, F5 = executar.')

    # ------------------------------------------------------------------ UI
    def _menu(self, parent, **kw):
        opts = dict(tearoff=0)
        c = TEMAS.get(self.theme)
        if c:
            opts.update(background=c['bg'], foreground=c['fg'], activebackground=c['fg'],
                        activeforeground=c['bg'], disabledforeground=c['dim'], selectcolor=c['fg'])
        opts.update(kw)
        return tk.Menu(parent, **opts)

    def _build_menu(self):
        r = self.root
        mb = self._menu(r, tearoff=1)
        m = self._menu(mb)
        m.add_command(label='Novo', accelerator='Ctrl+N', command=self.cmd_new)
        m.add_command(label='Abrir...', accelerator='Ctrl+O', command=self.cmd_open)
        m.add_command(label='Salvar', accelerator='Ctrl+S', command=self.cmd_save)
        m.add_command(label='Salvar como...', command=self.cmd_saveas)
        m.add_separator()
        m.add_command(label='Sair', command=self.cmd_quit)
        mb.add_cascade(label='Arquivo', menu=m)
        m = self._menu(mb)
        m.add_command(label='Executar / continuar', accelerator='F5', command=self.cmd_run)
        m.add_command(label='Pausar', accelerator='F6', command=self.cmd_pause)
        m.add_command(label='Passo adiante', accelerator='F10', command=self.cmd_step)
        m.add_command(label='Voltar um passo', accelerator='Shift+F10', command=self.cmd_back)
        m.add_command(label='Parar (voltar a editar)', accelerator='Shift+F5', command=self.cmd_stop)
        m.add_command(label='Reiniciar', accelerator='Ctrl+R', command=self.cmd_restart)
        m.add_separator()
        m.add_command(label='Alternar breakpoint na linha do cursor', accelerator='F9',
                      command=self.toggle_bp_cursor)
        m.add_command(label='Remover todos os breakpoints', command=self.clear_bps)
        if self.mobile:    # no celular não cabe o controle deslizante de atraso
            m.add_separator()
            sm = self._menu(m)
            for ms in (0, 100, 250, 500, 1000):
                sm.add_radiobutton(label=('%d ms' % ms) if ms else 'Sem atraso',
                                   variable=self.speed, value=ms)
            m.add_cascade(label='Atraso entre passos', menu=sm)
        mb.add_cascade(label='Executar', menu=m)
        m = self._menu(mb)
        for nome in EXEMPLOS:
            m.add_command(label=nome, command=lambda n=nome: self.load_example(n))
        mb.add_cascade(label='Exemplos', menu=m)
        m = self._menu(mb)
        if self.mobile:
            m.add_command(label='Aumentar fonte do código', command=lambda: self._change_font(1))
            m.add_command(label='Diminuir fonte do código', command=lambda: self._change_font(-1))
            m.add_command(label='Tamanho padrão da fonte', command=lambda: self._change_font(0))
            m.add_separator()
        m.add_command(label='Limpar console', command=self.cmd_clear_console)
        m.add_command(label='Limpar variáveis', command=self.cmd_clear_vars)
        m.add_separator()
        m.add_radiobutton(label='Tema claro (padrão)', variable=self.theme_var, value='claro',
                          command=self._on_theme)
        m.add_radiobutton(label='Tema preto e branco', variable=self.theme_var, value='pb',
                          command=self._on_theme)
        mb.add_cascade(label='Exibir', menu=m)
        m = self._menu(mb)
        m.add_command(label='Documentação', command=self.cmd_docs)
        m.add_command(label='Sobre / atalhos', command=self.cmd_about)
        m.add_command(label='Créditos', command=self.cmd_credits)
        m.add_separator()
        for val, lab in (('auto', 'Interface: automática'), ('desktop', 'Interface: computador'),
                         ('mobile', 'Interface: celular')):
            m.add_radiobutton(label=lab, variable=self.ui_mode, value=val, command=self._on_ui_mode)
        mb.add_cascade(label='Ajuda', menu=m)
        mb.add_command(label='Créditos', command=self.cmd_credits)   # botão ao lado de "Ajuda"
        r.config(menu=mb)

    def _build_ui(self):
        self._apply_ttk_theme()          # antes de criar os widgets
        if self.mobile:
            self._build_ui_mobile()
        else:
            self._build_ui_desktop()
        self._apply_text_theme()         # cores dos campos de texto (editor, calha, console, tabela)

    # ----------------------------------------------------------------- temas
    def _on_theme(self):
        t = self.theme_var.get()
        if t in TEMAS and t != self.theme:
            self.theme = t
            save_prefs(tema=t)
            # reconstrói a janela (mantém código, sessão e console); adiado porque o menu
            # que chamou este comando não pode ser destruído enquanto ainda está aberto
            self.root.after(50, lambda: self._rebuild(self.mobile))

    def _apply_ttk_theme(self):
        r = self.root
        st = ttk.Style(r)
        c = TEMAS.get(self.theme)
        if not c:
            if self._theme0 is not None:         # voltando ao tema claro: restaura o original
                try:
                    st.theme_use(self._theme0)
                    if self._root_bg0:
                        r.configure(background=self._root_bg0)
                except Exception:
                    pass
                self._theme0 = None
            return
        try:
            if self._theme0 is None:
                self._theme0 = st.theme_use()
            # um tema que aceita cores (e que não seja o original, para poder voltar sem sobras)
            base = next((n for n in ('clam', 'alt', 'default')
                         if n != self._theme0 and n in st.theme_names()), None)
            if base:
                st.theme_use(base)
            r.configure(background=c['bg'])
            st.configure('.', background=c['bg'], foreground=c['fg'], fieldbackground=c['bg'],
                         troughcolor=c['chrome'], bordercolor=c['line'], darkcolor=c['bg'],
                         lightcolor=c['bg'], insertcolor=c['fg'], focuscolor=c['line'],
                         selectbackground=c['sel_bg'], selectforeground=c['sel_fg'])
            st.map('.', foreground=[('disabled', c['dim'])])
            st.configure('TButton', background=c['chrome'])
            st.map('TButton', background=[('disabled', c['bg']), ('pressed', c['press']),
                                          ('active', c['hover'])])
            st.configure('TNotebook', background=c['bg'], bordercolor=c['line'])
            st.configure('TNotebook.Tab', background=c['chrome'], foreground=c['fg'])
            st.map('TNotebook.Tab', background=[('selected', c['fg']), ('active', c['hover'])],
                   foreground=[('selected', c['bg'])])
            st.configure('Treeview', background=c['bg'], fieldbackground=c['bg'], foreground=c['fg'])
            st.map('Treeview', background=[('selected', c['line'])], foreground=[('selected', c['fg'])])
            st.configure('Treeview.Heading', background=c['chrome'], foreground=c['fg'])
            st.map('Treeview.Heading', background=[('active', c['hover'])])
            st.configure('TScrollbar', background=c['press'], arrowcolor=c['fg'])
            st.configure('TScale', background=c['press'])
            st.configure('TSeparator', background=c['line'])
        except Exception:
            pass

    def _apply_text_theme(self):
        c = TEMAS.get(self.theme)
        if not c:
            return
        e = self.editor
        e.configure(background=c['bg'], foreground=c['fg'], insertbackground=c['fg'],
                    selectbackground=c['sel_bg'], selectforeground=c['sel_fg'])
        for tag, opts in c['tags'].items():
            e.tag_configure(tag, **opts)
        self.gutter.configure(background=c['gutter_bg'], foreground=c['gutter_fg'])
        self.gutter.tag_configure('bp', foreground=c['fg'])
        self.console.configure(background=c['bg'], foreground=c['fg'], insertbackground=c['fg'],
                               selectbackground=c['sel_bg'], selectforeground=c['sel_fg'])
        self.tree.tag_configure('chg', background=c['fg'], foreground=c['bg'])

    def _build_ui_desktop(self):
        r = self.root
        mono = tkfont.nametofont('TkFixedFont').copy()
        mono.configure(size=12)
        bold = mono.copy()
        bold.configure(weight='bold')
        self.mono = mono
        self.bold = bold

        tb = ttk.Frame(r)
        tb.pack(side='top', fill='x', padx=6, pady=4)

        def btn(text, cmd):
            b = ttk.Button(tb, text=text, command=cmd)
            b.pack(side='left', padx=2)
            return b
        btn('Abrir', self.cmd_open)
        btn('Salvar', self.cmd_save)
        ttk.Separator(tb, orient='vertical').pack(side='left', fill='y', padx=6)
        self.b_back = btn('◀ Voltar', self.cmd_back)
        self.b_step = btn('Passo ▶', self.cmd_step)
        self.b_run = btn('▶ Executar', self.cmd_run)
        self.b_pause = btn('❚❚ Pausar', self.cmd_pause)
        self.b_stop = btn('■ Parar', self.cmd_stop)
        self.b_restart = btn('↻ Reiniciar', self.cmd_restart)
        ttk.Separator(tb, orient='vertical').pack(side='left', fill='y', padx=6)
        self.speed_lbl = ttk.Label(tb, text='Atraso: 0 ms')
        self.speed_lbl.pack(side='left')
        self.speed_scale = ttk.Scale(tb, from_=0, to=1000, orient='horizontal', length=150,
                                     command=self._on_speed)
        self.speed_scale.pack(side='left', padx=4)
        self.speed_scale.set(self.speed.get())
        self._on_speed(self.speed.get())

        self.status = ttk.Label(r, anchor='w', relief='sunken', padding=(6, 2))
        self.status.pack(side='bottom', fill='x')

        pw = ttk.PanedWindow(r, orient='horizontal')
        pw.pack(fill='both', expand=True)

        # editor + calha de números
        left = ttk.Frame(pw)
        left.rowconfigure(0, weight=1)
        left.columnconfigure(1, weight=1)
        self.gutter = tk.Text(left, width=7, padx=4, takefocus=0, borderwidth=0, background='#f0f0f0',
                              foreground='#888888', state='disabled', font=mono, wrap='none',
                              cursor='arrow', highlightthickness=0)
        self.gutter.tag_configure('bp', foreground='#d00000')
        self.editor = tk.Text(left, undo=True, wrap='none', font=mono, padx=6, insertwidth=2,
                              highlightthickness=0, borderwidth=0)
        self.vsb = ttk.Scrollbar(left, orient='vertical', command=self._yview)
        self.hsb = ttk.Scrollbar(left, orient='horizontal', command=self.editor.xview)
        self.editor.configure(yscrollcommand=self._yscroll, xscrollcommand=self.hsb.set)
        self.gutter.grid(row=0, column=0, sticky='ns')
        self.editor.grid(row=0, column=1, sticky='nsew')
        self.vsb.grid(row=0, column=2, sticky='ns')
        self.hsb.grid(row=1, column=1, sticky='ew')
        e = self.editor
        self._editor_tags(e, bold)
        e.bind('<<Modified>>', self.on_modified)
        self.gutter.bind('<Button-1>', self.on_gutter_click)
        self.gutter.bind('<MouseWheel>', self._gutter_wheel)
        self.gutter.bind('<Button-4>', lambda ev: self._gutter_scroll(-3))
        self.gutter.bind('<Button-5>', lambda ev: self._gutter_scroll(3))
        pw.add(left, weight=3)

        # painel direito
        pw2 = ttk.PanedWindow(pw, orient='vertical')
        vf = ttk.LabelFrame(pw2, text='Variáveis (em destaque: o que mudou neste passo)')
        self.tree = ttk.Treeview(vf, columns=('esc', 'nome', 'tipo', 'valor'), show='headings', height=10)
        for c, t, w in (('esc', 'Escopo', 90), ('nome', 'Nome', 100), ('tipo', 'Tipo', 130), ('valor', 'Valor', 260)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor='w', stretch=(c == 'valor'))
        self.tree.tag_configure('chg', background='#ffe3a3')
        tsb = ttk.Scrollbar(vf, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=tsb.set)
        vbar = ttk.Frame(vf)
        vbar.pack(side='top', fill='x')
        ttk.Button(vbar, text='Limpar', command=self.cmd_clear_vars).pack(side='right', padx=2, pady=(0, 2))
        tsb.pack(side='right', fill='y')
        self.tree.pack(fill='both', expand=True)
        pw2.add(vf, weight=2)

        cf = ttk.LabelFrame(pw2, text='Console')
        self.input_row = ttk.Frame(cf)
        self.input_lbl = ttk.Label(self.input_row, text='')
        self.input_lbl.pack(side='left', padx=4)
        self.input_var = tk.StringVar()
        self.input_entry = ttk.Entry(self.input_row, textvariable=self.input_var, width=30)
        self.input_entry.pack(side='left', fill='x', expand=True, padx=4, pady=3)
        self.input_entry.bind('<Return>', self.on_input)
        ttk.Button(self.input_row, text='Enviar', command=self.on_input).pack(side='left', padx=4)
        self.console = tk.Text(cf, height=12, bg='#1e1e1e', fg='#e6e6e6', insertbackground='white',
                               state='disabled', font=mono, wrap='word', highlightthickness=0)
        csb = ttk.Scrollbar(cf, orient='vertical', command=self.console.yview)
        self.console.configure(yscrollcommand=csb.set)
        self.input_row.pack(side='bottom', fill='x')
        self.input_row.pack_forget()
        cbar = ttk.Frame(cf)
        cbar.pack(side='top', fill='x')
        ttk.Button(cbar, text='Limpar', command=self.cmd_clear_console).pack(side='right', padx=2, pady=(0, 2))
        csb.pack(side='right', fill='y')
        self.console.pack(fill='both', expand=True)
        pw2.add(cf, weight=3)
        pw.add(pw2, weight=2)

    def _editor_tags(self, e, bold):
        e.tag_configure('kw', foreground='#0000c0', font=bold)
        e.tag_configure('ty', foreground='#007070', font=bold)
        e.tag_configure('fn', foreground='#7a3e9d')
        e.tag_configure('str', foreground='#a31515')
        e.tag_configure('com', foreground='#008000')
        e.tag_configure('num', foreground='#098658')
        e.tag_configure('cur', background='#fff2a8')
        e.tag_configure('err', background='#ffb8b8')
        e.tag_raise('sel')

    # ------------------------------------------------ interface de celular
    def _px(self, n):
        """Converte pixels 'de PC' em pixels reais desta tela (dpi alto no celular)."""
        return max(1, int(n * self.sc))

    def _default_font_size(self):
        return 9 if self.sc >= 2 else 12

    def _set_geometry(self):
        if not self.mobile:
            self.root.geometry('1320x800')
        elif not IS_ANDROID:                 # pré-visualização da interface de celular no PC
            self.root.geometry('560x960')

    def _build_ui_mobile(self):
        r = self.root
        px = self._px
        st = ttk.Style(r)
        ui = tkfont.nametofont('TkDefaultFont')
        self.ui_font = ui
        mono = tkfont.nametofont('TkFixedFont').copy()
        mono.configure(size=self.font_size)
        bold = mono.copy()
        bold.configure(weight='bold')
        self.mono = mono
        self.bold = bold
        cw = max(1, ui.measure('0'))

        # estilos "para toque": botões sem largura mínima, abas e linhas mais altas
        st.configure('Touch.TButton', padding=(px(3), px(3)), width=0, justify='center')
        st.configure('Touch.TNotebook.Tab', padding=(px(6), px(3)))
        st.configure('Touch.Treeview', font=ui, rowheight=ui.metrics('linespace') + px(2) + 2)
        st.configure('Touch.Treeview.Heading', font=ui)
        try:   # conserta a cor das linhas destacadas (tag) no Tk 8.6.9
            fix = lambda o: [x for x in st.map('Treeview', query_opt=o) if x[:2] != ('!disabled', '!selected')]
            st.map('Touch.Treeview', foreground=fix('foreground'), background=fix('background'))
        except Exception:
            pass

        # barra de botões: ocupa toda a largura e troca "ícone + texto" por só ícone se faltar espaço
        tb = ttk.Frame(r)
        tb.pack(side='top', fill='x', padx=px(2), pady=px(2))
        spec = (('b_back', '|◀', 'Voltar', self.cmd_back),
                ('b_step', '▶|', 'Passo', self.cmd_step),
                ('b_run', '▶', 'Executar', self.cmd_run),
                ('b_pause', '❚❚', 'Pausar', self.cmd_pause),
                ('b_stop', '■', 'Parar', self.cmd_stop),
                ('b_restart', '↻', 'Reiniciar', self.cmd_restart))
        self._tb_spec = [(icon, label) for _a, icon, label, _c in spec]
        self._tb_btns = []
        for i, (attr, icon, label, cmd) in enumerate(spec):
            b = ttk.Button(tb, text=icon, style='Touch.TButton', width=0, command=cmd)
            b.grid(row=0, column=i, sticky='nsew', padx=px(1))
            tb.columnconfigure(i, weight=1, uniform='tb')
            setattr(self, attr, b)
            self._tb_btns.append(b)
        self._tb_w = 0
        tb.bind('<Configure>', lambda ev: self._fit_toolbar(ev.width))

        self.status = ttk.Label(r, anchor='w', relief='sunken', padding=(px(2), px(1)))
        self.status.pack(side='bottom', fill='x')
        self._wrap = 0

        self.body = ttk.Frame(r)
        self.body.pack(fill='both', expand=True)

        # ---- editor + calha de números
        ed = ttk.Frame(self.body)
        self.ed_frame = ed
        ed.rowconfigure(0, weight=1)
        ed.columnconfigure(1, weight=1)
        self.gutter = tk.Text(ed, width=6, height=4, padx=px(1), takefocus=0, borderwidth=0,
                              background='#f0f0f0', foreground='#888888', state='disabled', font=mono,
                              wrap='none', cursor='arrow', highlightthickness=0)
        self.gutter.tag_configure('bp', foreground='#d00000')
        self.editor = tk.Text(ed, undo=True, wrap='none', font=mono, padx=px(2), width=10, height=4,
                              insertwidth=max(2, int(self.sc * 1.2)), highlightthickness=0, borderwidth=0)
        self.vsb = ttk.Scrollbar(ed, orient='vertical', command=self._yview)
        self.hsb = ttk.Scrollbar(ed, orient='horizontal', command=self.editor.xview)
        self.editor.configure(yscrollcommand=self._yscroll, xscrollcommand=self.hsb.set)
        self.gutter.grid(row=0, column=0, sticky='ns')
        self.editor.grid(row=0, column=1, sticky='nsew')
        self.vsb.grid(row=0, column=2, sticky='ns')
        self.hsb.grid(row=1, column=1, sticky='ew')
        e = self.editor
        self._editor_tags(e, bold)
        e.bind('<<Modified>>', self.on_modified)
        self.gutter.bind('<Button-1>', self.on_gutter_click)
        self.gutter.bind('<MouseWheel>', self._gutter_wheel)
        self.gutter.bind('<Button-4>', lambda ev: self._gutter_scroll(-3))
        self.gutter.bind('<Button-5>', lambda ev: self._gutter_scroll(3))

        # ---- painel lateral: abas "Variáveis" e "Console" (cada uma ocupa o painel todo)
        self.side = ttk.Notebook(self.body, style='Touch.TNotebook')

        vf = ttk.Frame(self.side)
        vf.rowconfigure(0, weight=1)
        vf.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(vf, columns=('esc', 'nome', 'tipo', 'valor'), show='headings',
                                 height=4, style='Touch.Treeview', displaycolumns=('nome', 'tipo', 'valor'))
        for c, t, n, stretch in (('esc', 'Escopo', 8, False), ('nome', 'Nome', 9, False),
                                 ('tipo', 'Tipo', 10, False), ('valor', 'Valor', 14, True)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=n * cw, minwidth=n * cw, anchor='w', stretch=stretch)
        self.tree.tag_configure('chg', background='#ffe3a3')
        tsb = ttk.Scrollbar(vf, orient='vertical', command=self.tree.yview)
        thsb = ttk.Scrollbar(vf, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=tsb.set, xscrollcommand=thsb.set)
        self.tree.grid(row=0, column=0, sticky='nsew')
        tsb.grid(row=0, column=1, sticky='ns')
        thsb.grid(row=1, column=0, sticky='ew')
        self.vars_tab = vf

        cf = ttk.Frame(self.side)
        cf.rowconfigure(0, weight=1)
        cf.columnconfigure(0, weight=1)
        self.console = tk.Text(cf, height=4, width=10, bg='#1e1e1e', fg='#e6e6e6', insertbackground='white',
                               state='disabled', font=mono, wrap='word', highlightthickness=0, padx=px(2))
        csb = ttk.Scrollbar(cf, orient='vertical', command=self.console.yview)
        self.console.configure(yscrollcommand=csb.set)
        self.console.grid(row=0, column=0, sticky='nsew')
        csb.grid(row=0, column=1, sticky='ns')
        # linha do leia(): rótulo em cima, campo + botão embaixo (só aparece quando o programa pede)
        self.input_row = ttk.Frame(cf)
        self.input_row.columnconfigure(0, weight=1)
        self.input_lbl = ttk.Label(self.input_row, text='')
        self.input_lbl.grid(row=0, column=0, columnspan=2, sticky='w', padx=px(2))
        self.input_var = tk.StringVar(r)
        self.input_entry = ttk.Entry(self.input_row, textvariable=self.input_var, font=mono, width=8)
        self.input_entry.grid(row=1, column=0, sticky='ew', padx=px(2), pady=px(2))
        self.input_entry.bind('<Return>', self.on_input)
        ttk.Button(self.input_row, text='Enviar', style='Touch.TButton', width=0,
                   command=self.on_input).grid(row=1, column=1, padx=px(2), pady=px(2))
        self.input_row.grid(row=1, column=0, columnspan=2, sticky='ew')
        self.input_row.grid_remove()
        self.console_tab = cf

        self.side.add(vf, text='Variáveis', sticky='nsew')
        self.side.add(cf, text='Console', sticky='nsew')
        ttk.Button(self.side, text='Limpar', style='Touch.TButton', width=0,
                   command=self._clear_current_tab).place(relx=1.0, x=-px(2), y=px(1), anchor='ne')

        self._land = None
        self._layout_mobile(IS_ANDROID and r.winfo_screenwidth() >= r.winfo_screenheight())

    def _layout_mobile(self, land):
        """Paisagem: editor à esquerda e painel à direita. Retrato: editor em cima e painel embaixo."""
        self._land = land
        b = self.body
        self.ed_frame.grid_forget()
        self.side.grid_forget()
        for i in (0, 1):
            b.rowconfigure(i, weight=0, uniform='')
            b.columnconfigure(i, weight=0, uniform='')
        if land:
            b.rowconfigure(0, weight=1)
            b.columnconfigure(0, weight=6, uniform='c')
            b.columnconfigure(1, weight=4, uniform='c')
            self.ed_frame.grid(row=0, column=0, sticky='nsew')
            self.side.grid(row=0, column=1, sticky='nsew', padx=(self._px(2), 0))
        else:
            b.columnconfigure(0, weight=1)
            b.rowconfigure(0, weight=5, uniform='r')
            b.rowconfigure(1, weight=4, uniform='r')
            self.ed_frame.grid(row=0, column=0, sticky='nsew')
            self.side.grid(row=1, column=0, sticky='nsew', pady=(self._px(2), 0))

    def _on_root_configure(self, ev):
        if not self.mobile or self.side is None or ev.widget is not self.root:
            return
        w, h = ev.width, ev.height
        if w < 50 or h < 50:
            return
        land = self._land
        if land and w < h * 0.9:      # histerese: evita ficar trocando de layout perto do quadrado
            land = False
        elif not land and w > h * 1.1:
            land = True
        if land != self._land:
            self._layout_mobile(land)
        wrap = max(100, w - self._px(10))
        if wrap != self._wrap:
            self._wrap = wrap
            self.status.configure(wraplength=wrap)

    def _fit_toolbar(self, width):
        if width < 30 or width == self._tb_w or not self._tb_btns:
            return
        self._tb_w = width
        f = self.ui_font
        slot = width / len(self._tb_spec) - 2 * self._px(3) - self._px(8)

        def need(fmt):
            return max(f.measure(fmt.format(i, l)) for i, l in self._tb_spec)
        if need('{0} {1}') <= slot:
            fmt = '{0} {1}'          # ▶ Executar
        elif need('{1}') <= slot:
            fmt = '{0}\n{1}'         # ícone em cima, nome embaixo
        else:
            fmt = '{0}'              # só o ícone
        for b, (i, l) in zip(self._tb_btns, self._tb_spec):
            b.configure(text=fmt.format(i, l))

    def _change_font(self, delta):
        n = self.font_size + delta if delta else self._default_font_size()
        n = max(6, min(26, n))
        self.font_size = n
        self.mono.configure(size=n)
        self.bold.configure(size=n)
        self.set_status('Tamanho da fonte do código: %d' % n)

    def _reveal_console(self):
        """No celular, mostra a aba Console (onde aparecem o leia() e as mensagens de erro)."""
        if self.side is not None:
            try:
                self.side.select(self.console_tab)
            except Exception:
                pass

    def _show_input_row(self):
        if self.mobile:
            self.input_row.grid()
        elif not self.input_row.winfo_ismapped():
            self.input_row.pack(side='bottom', fill='x')

    def _hide_input_row(self):
        if self.mobile:
            self.input_row.grid_remove()
        else:
            self.input_row.pack_forget()

    # ------------------------------------- troca de interface em tempo real
    def _on_ui_mode(self):
        self.mode = self.ui_mode.get()
        want = want_mobile(self.mode)
        if want != self.mobile:
            # adia: não dá para destruir o menu enquanto ele ainda está executando o comando
            self.root.after(50, lambda: self._rebuild(want))

    def _rebuild(self, mobile):
        r = self.root
        e = self.editor
        text = e.get('1.0', 'end-1c')
        cursor = e.index('insert')
        top = e.index('@0,0')
        dirty = self.dirty
        ctext = self.console_text
        status = self.status.cget('text')
        if self.hl_job:
            r.after_cancel(self.hl_job)
            self.hl_job = None
        self.mobile = mobile
        self.side = None
        r.config(menu='')
        for w in list(r.winfo_children()):
            w.destroy()
        self.console_text = ''
        self._gut_key = None
        self._input_open = False
        self._set_geometry()
        self._build_menu()
        self._build_ui()
        e = self.editor
        e.insert('1.0', text)
        e.edit_modified(False)
        e.edit_reset()
        e.mark_set('insert', cursor)
        self.highlight()
        self.update_gutter(force=True)
        self.dirty = dirty
        self.update_title()
        self._set_console(ctext)
        self.set_status(status)
        if self.sess is not None:
            self.refresh()
        else:
            self.update_buttons()
        r.after(150, lambda: self._restore_view(top))

    def _restore_view(self, top):
        try:
            self.editor.yview(top)
        except Exception:
            pass

    def _bind_keys(self):
        r = self.root
        r.bind('<F5>', lambda ev: self.cmd_run())
        r.bind('<F6>', lambda ev: self.cmd_pause())
        r.bind('<F10>', lambda ev: self.cmd_step())
        r.bind('<Shift-F10>', lambda ev: self.cmd_back())
        r.bind('<Shift-F5>', lambda ev: self.cmd_stop())
        r.bind('<F9>', lambda ev: self.toggle_bp_cursor())
        r.bind('<Control-r>', lambda ev: self.cmd_restart())
        r.bind('<Control-o>', lambda ev: self.cmd_open())
        r.bind('<Control-s>', lambda ev: self.cmd_save())
        r.bind('<Control-n>', lambda ev: self.cmd_new())
        r.protocol('WM_DELETE_WINDOW', self.cmd_quit)
        r.bind('<Configure>', self._on_root_configure, add='+')   # orientação (só interface de celular)

    # --------------------------------------------------- rolagem sincronizada
    def _yview(self, *args):
        self.editor.yview(*args)
        self.gutter.yview(*args)

    def _yscroll(self, a, b):
        self.vsb.set(a, b)
        self.gutter.yview_moveto(a)

    def _gutter_scroll(self, n):
        self.editor.yview_scroll(n, 'units')
        return 'break'

    def _gutter_wheel(self, ev):
        return self._gutter_scroll(-1 if ev.delta > 0 else 1)

    def _on_speed(self, v):
        self.speed.set(int(float(v)))
        self.speed_lbl.config(text='Atraso: %d ms' % self.speed.get())

    # ------------------------------------------------------ editor / arquivo
    def set_status(self, text):
        self.status.config(text=text)

    def update_title(self):
        name = os.path.basename(self.path) if self.path else 'sem título'
        self.root.title('%s%s - VisuAlg.py' % (name, ' *' if self.dirty else ''))

    def set_source(self, text):
        self.cmd_stop(silent=True)
        self.editor.delete('1.0', 'end')
        self.editor.insert('1.0', text)
        self.editor.edit_modified(False)
        self.editor.edit_reset()
        self.editor.mark_set('insert', '1.0')
        self.dirty = False
        self.highlight()
        self.update_gutter(force=True)
        self.update_title()

    def on_modified(self, ev=None):
        if not self.editor.edit_modified():
            return
        self.editor.edit_modified(False)
        self.dirty = True
        if self.sess is not None:
            self.cmd_stop(silent=True)
        if self.hl_job:
            self.root.after_cancel(self.hl_job)
        self.hl_job = self.root.after(120, self.highlight)
        self.update_gutter()
        self.update_title()

    def highlight(self):
        self.hl_job = None
        e = self.editor
        for t in ('kw', 'ty', 'fn', 'str', 'com', 'num'):
            e.tag_remove(t, '1.0', 'end')
        text = e.get('1.0', 'end-1c')
        blocks = []
        for m in BLOCK_RE.finditer(text):
            if m.group().startswith('{'):
                blocks.append((m.start(), m.end()))
                e.tag_add('com', '1.0+%dc' % m.start(), '1.0+%dc' % m.end())
        pos = 0
        for ln, line in enumerate(text.split('\n'), 1):
            start, pos = pos, pos + len(line) + 1
            for m in HL_RE.finditer(line):
                if blocks and any(a <= start + m.start() < b for a, b in blocks):
                    continue
                g = m.lastgroup
                if g == 'id':
                    w = strip_accents(m.group()).lower()
                    if w in TYPE_KW or w == 'vetor':
                        tag = 'ty'
                    elif w in KEYWORDS:
                        tag = 'kw'
                    elif w in BUILTINS or w in ('pi', 'rand', 'randi'):
                        tag = 'fn'
                    else:
                        continue
                else:
                    tag = g
                e.tag_add(tag, '%d.%d' % (ln, m.start()), '%d.%d' % (ln, m.end()))

    def update_gutter(self, force=False):
        n = int(self.editor.index('end-1c').split('.')[0])
        key = (n, frozenset(self.bps))
        if key == self._gut_key and not force:
            return
        self._gut_key = key
        g = self.gutter
        g.configure(state='normal')
        g.delete('1.0', 'end')
        g.insert('1.0', '\n'.join(('●' if i in self.bps else ' ') + '%4d ' % i for i in range(1, n + 1)))
        g.tag_remove('bp', '1.0', 'end')
        for i in self.bps:
            if i <= n:
                g.tag_add('bp', '%d.0' % i, '%d.1' % i)
        g.configure(state='disabled')
        g.yview_moveto(self.editor.yview()[0])

    def on_gutter_click(self, ev):
        line = int(self.gutter.index('@%d,%d' % (ev.x, ev.y)).split('.')[0])
        self.toggle_bp(line)
        return 'break'

    def toggle_bp(self, line):
        if line in self.bps:
            self.bps.discard(line)
        else:
            self.bps.add(line)
        self.update_gutter(force=True)

    def toggle_bp_cursor(self):
        self.toggle_bp(int(self.editor.index('insert').split('.')[0]))

    def clear_bps(self):
        self.bps.clear()
        self.update_gutter(force=True)

    def confirm_discard(self):
        if not self.dirty:
            return True
        return messagebox.askyesno('VisuAlg.py', 'Há alterações não salvas. Descartar?')

    def cmd_new(self):
        if self.confirm_discard():
            self.path = None
            self.set_source('algoritmo "semnome"\nvar\n\ninicio\n   \nfimalgoritmo\n')

    def load_example(self, nome):
        if self.confirm_discard():
            self.path = None
            self.set_source(EXEMPLOS[nome])
            self.set_status('Exemplo carregado: %s' % nome)

    def load_path(self, path):
        try:
            text, enc, crlf = read_source(path)
        except Exception as ex:
            messagebox.showerror('VisuAlg.py', 'Não foi possível abrir o arquivo:\n%s' % ex)
            return
        self.path, self.encoding, self.crlf = path, enc, crlf
        self.set_source(text)
        self.set_status('Arquivo aberto: %s' % path)

    def cmd_open(self):
        if not self.confirm_discard():
            return
        p = filedialog.askopenfilename(title='Abrir algoritmo',
                                       filetypes=[('Algoritmos VisuAlg', '*.alg'), ('Texto', '*.txt'),
                                                  ('Todos os arquivos', '*.*')])
        if p:
            self.load_path(p)

    def cmd_save(self):
        if not self.path:
            return self.cmd_saveas()
        self._write(self.path)

    def cmd_saveas(self):
        p = filedialog.asksaveasfilename(title='Salvar algoritmo', defaultextension='.alg',
                                         filetypes=[('Algoritmos VisuAlg', '*.alg'), ('Todos os arquivos', '*.*')])
        if p:
            self.path = p
            self._write(p)

    def _write(self, path):
        text = self.editor.get('1.0', 'end-1c')
        if self.crlf:
            text = text.replace('\n', '\r\n')
        try:
            try:
                data = text.encode(self.encoding)
            except UnicodeEncodeError:
                data = text.encode('utf-8')
                self.encoding = 'utf-8'
            with open(path, 'wb') as f:
                f.write(data)
        except Exception as ex:
            messagebox.showerror('VisuAlg.py', 'Não foi possível salvar:\n%s' % ex)
            return
        self.dirty = False
        self.update_title()
        self.set_status('Salvo em %s' % path)

    def cmd_quit(self):
        if self.confirm_discard():
            self._cancel_after()
            self.root.destroy()

    def cmd_about(self):
        messagebox.showinfo('VisuAlg.py', __doc__.split('LINGUAGEM SUPORTADA')[0].strip())

    # ----------------------------- páginas de texto (documentação e créditos)
    def _page_colors(self):
        c = TEMAS.get(self.theme)
        if c:
            return dict(bg=c['bg'], fg=c['fg'], code=c['chrome'], chip=c['chrome'], chipfg=c['fg'],
                        sel=c['fg'], selfg=c['bg'], mute='#9a9a9a')
        return dict(bg='#ffffff', fg='#1a1a1a', code='#eef0f4', chip='#e3e6ec', chipfg='#1a1a1a',
                    sel='#1f4e9e', selfg='#ffffff', mute='#5a5a5a')

    def _close_page(self):
        pg = getattr(self, '_page', None)
        self._page = None
        if pg is not None:
            try:
                pg.destroy()
            except Exception:
                pass

    def _open_page(self, title, tabs, footer='', header=None):
        """Abre uma página de texto com quebra de linha e rolagem.
        No celular ocupa a janela inteira; no PC abre numa janela própria.
        tabs = [(nome, blocos), ...]; com mais de uma aba aparece uma fileira de abas que quebra de linha."""
        r = self.root
        px = self._px
        col = self._page_colors()
        bg, fg, code_bg, chip, chipfg = col['bg'], col['fg'], col['code'], col['chip'], col['chipfg']
        sel, selfg, mute = col['sel'], col['selfg'], col['mute']
        header = header or title
        self._close_page()
        if self.mobile:
            host = page = tk.Frame(r, bg=bg)
            page.place(x=0, y=0, relwidth=1, relheight=1)
            page.lift()
        else:
            host = tk.Toplevel(r)
            host.title(title)
            host.configure(bg=bg)
            w, h = 820, 680
            x = r.winfo_rootx() + max(0, (r.winfo_width() - w) // 2)
            y = r.winfo_rooty() + max(0, (r.winfo_height() - h) // 2)
            host.geometry('%dx%d+%d+%d' % (w, h, x, y))
            host.minsize(420, 320)
            host.transient(r)
            host.bind('<Escape>', lambda ev: self._close_page())
            page = tk.Frame(host, bg=bg)
            page.pack(fill='both', expand=True)
        self._page = host

        size = max(7, self.font_size) if self.mobile else 11
        base = tkfont.nametofont('TkDefaultFont').copy()
        base.configure(size=size)
        bold = base.copy()
        bold.configure(weight='bold')
        h1 = base.copy()
        h1.configure(size=size + 3, weight='bold')
        h2 = base.copy()
        h2.configure(size=size + 1, weight='bold')
        mono = tkfont.nametofont('TkFixedFont').copy()
        mono.configure(size=max(6, size - 1))
        small = base.copy()
        small.configure(size=max(4, size // 2))

        # ---- cabeçalho: título + botão Fechar
        head = tk.Frame(page, bg=bg)
        head.pack(side='top', fill='x', padx=px(4), pady=(px(3), px(1)))
        title_lbl = tk.Label(head, text=header, font=h1, bg=bg, fg=fg, anchor='w')
        title_lbl.pack(side='left', fill='x', expand=True)
        tk.Button(head, text='Fechar', font=base, command=self._close_page, bg=chip, fg=chipfg,
                  activebackground=sel, activeforeground=selfg, relief='flat', borderwidth=0,
                  highlightthickness=0, padx=px(6), pady=px(2)).pack(side='right')

        # ---- abas (só quando há mais de uma); quebram de linha conforme a largura da tela
        labels = []
        if len(tabs) > 1:
            chips = tk.Frame(page, bg=bg)
            chips.pack(side='top', fill='x', padx=px(4), pady=px(2))
            for i, (name, _blocos) in enumerate(tabs):
                lab = tk.Label(chips, text=name, font=base, bg=chip, fg=chipfg, padx=px(5), pady=px(2),
                               cursor='hand2')
                lab.bind('<Button-1>', lambda ev, i=i: render(i))
                labels.append(lab)
            flow_w = [0]

            def flow(width):
                if width < 30 or width == flow_w[0]:
                    return
                flow_w[0] = width
                gap = px(2)
                x = row = colm = 0
                for lab in labels:
                    need = base.measure(lab.cget('text')) + 2 * px(5) + 2 * gap + 2
                    if x and x + need > width:
                        row += 1
                        x = colm = 0
                    lab.grid(row=row, column=colm, padx=gap, pady=gap)
                    x += need
                    colm += 1
            chips.bind('<Configure>', lambda ev: flow(ev.width))

        if footer:
            tk.Label(page, text=footer, font=small, bg=bg, fg=mute, anchor='w').pack(
                side='bottom', fill='x', padx=px(6), pady=px(2))

        # ---- texto rolável
        body = tk.Frame(page, bg=bg)
        body.pack(side='top', fill='both', expand=True, padx=px(4), pady=px(2))
        txt = tk.Text(body, wrap='word', font=base, bg=bg, fg=fg, relief='flat', borderwidth=0,
                      highlightthickness=0, padx=px(6), pady=px(4), cursor='arrow', width=10, height=10,
                      selectbackground=sel, selectforeground=selfg, insertwidth=0)
        sb = ttk.Scrollbar(body, orient='vertical', command=txt.yview)
        txt.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y')
        txt.pack(side='left', fill='both', expand=True)

        bw = base.measure('•  ')
        txt.tag_configure('h', font=h1, spacing1=px(10), spacing3=px(4))
        txt.tag_configure('h2', font=h2, spacing1=px(8), spacing3=px(3))
        txt.tag_configure('p', spacing3=px(5))
        txt.tag_configure('li', lmargin1=px(6), lmargin2=px(6) + bw, spacing1=px(1), spacing3=px(3))
        txt.tag_configure('b', font=bold)
        txt.tag_configure('ic', font=mono, background=code_bg)
        txt.tag_configure('code', font=mono, background=code_bg, lmargin1=px(6), lmargin2=px(6),
                          rmargin=px(6))
        try:
            txt.tag_configure('code', wrap='char')     # linhas de código longas quebram em vez de sumir
        except Exception:
            pass
        txt.tag_configure('rj', justify='right')
        txt.tag_configure('gap', font=small)

        counter = [0]

        def flash(msg):
            try:
                title_lbl.configure(text=msg)
                r.after(1600, lambda: _restore())
            except Exception:
                pass

        def _restore():
            try:
                title_lbl.configure(text=header)
            except Exception:
                pass

        def copy(code):
            try:
                r.clipboard_clear()
                r.clipboard_append(code)
                flash('Exemplo copiado!')
            except Exception:
                flash('Não foi possível copiar')

        def inline(s, tags):
            for part in re.split(r'(\*\*.+?\*\*|`.+?`)', s):
                if not part:
                    continue
                if part.startswith('**') and part.endswith('**') and len(part) > 4:
                    txt.insert('end', part[2:-2], tags + ('b',))
                elif part.startswith('`') and part.endswith('`') and len(part) > 2:
                    txt.insert('end', part[1:-1], tags + ('ic',))
                else:
                    txt.insert('end', part, tags)

        def render(i):
            txt.configure(state='normal')
            txt.delete('1.0', 'end')
            for blk in tabs[i][1]:
                kind, content = blk[0], blk[1]
                if kind in ('h', 'h2', 'p'):
                    inline(content, (kind,))
                    txt.insert('end', '\n', (kind,))
                elif kind == 'li':
                    txt.insert('end', '•  ', ('li',))
                    inline(content, ('li',))
                    txt.insert('end', '\n', ('li',))
                elif kind in ('code', 'syn'):
                    txt.insert('end', '\n', ('code',))                    # respiro em cima
                    for ln in content.split('\n'):
                        txt.insert('end', ln + '\n', ('code',))
                    if kind == 'code':                                   # "copiar" no canto direito
                        counter[0] += 1
                        tag = 'cp%d' % counter[0]
                        txt.tag_configure(tag, underline=True, foreground=mute)
                        txt.tag_bind(tag, '<Button-1>', lambda ev, c=content: copy(c))
                        txt.insert('end', 'copiar', ('code', 'rj', tag))
                        txt.insert('end', ' \n', ('code', 'rj'))
                    else:
                        txt.insert('end', '\n', ('code',))
                    txt.insert('end', '\n', ('gap',))
            txt.configure(state='disabled')
            txt.yview_moveto(0)
            for j, lab in enumerate(labels):
                lab.configure(bg=sel if j == i else chip, fg=selfg if j == i else chipfg)

        if self.mobile:        # no toque, arrastar o dedo rola o texto
            last = [0]

            def press(ev):
                last[0] = ev.y

            def drag(ev):
                d = last[0] - ev.y
                last[0] = ev.y
                if d:
                    try:
                        txt.yview_scroll(int(d), 'pixels')
                    except Exception:
                        pass
                return 'break'
            txt.bind('<ButtonPress-1>', press, add='+')
            txt.bind('<B1-Motion>', drag)

        render(0)
        host.lift()
        try:
            host.focus_set()
        except Exception:
            pass

    def cmd_docs(self):
        try:
            self._open_page('Documentação — VisuAlg', DOCS, DOCS_RODAPE, header='Documentação')
        except Exception as ex:
            messagebox.showerror('Documentação', 'Não foi possível abrir a documentação: %s' % ex)

    def cmd_credits(self):
        try:
            self._open_page('Créditos — %s' % CREDITOS_EQUIPE, [('Créditos', creditos_blocos())],
                            header='Créditos')
        except Exception:   # reserva: caixa simples, com o texto já quebrado em linhas curtas
            messagebox.showinfo('Créditos — %s' % CREDITOS_EQUIPE, texto_creditos(34))

    # ----------------------------------------------------------- execução
    def _cancel_after(self):
        if self.after_id:
            try:
                self.root.after_cancel(self.after_id)
            except Exception:
                pass
            self.after_id = None

    def _set_console(self, text):
        if '\f' in text:
            text = text.rsplit('\f', 1)[1]
        old = self.console_text
        if text == old:
            return
        cut = self._cut
        if cut and not text.startswith(old[:cut]):
            cut = self._cut = 0      # voltou para antes do ponto limpo (ou "limpatela"): mostra tudo
        c = self.console
        c.configure(state='normal')
        if text.startswith(old):
            c.insert('end', text[max(len(old), cut):])
        else:
            c.delete('1.0', 'end')
            c.insert('1.0', text[cut:])
        c.see('end')
        c.configure(state='disabled')
        self.console_text = text

    def cmd_clear_console(self):
        """Apaga o que está na tela do console. A execução continua: só o que sair daqui em diante aparece."""
        c = self.console
        c.configure(state='normal')
        c.delete('1.0', 'end')
        c.configure(state='disabled')
        self._cut = len(self.console_text)

    def cmd_clear_vars(self):
        """Esvazia a tabela de variáveis; ela se preenche de novo no próximo passo."""
        self.tree.delete(*self.tree.get_children())

    def _clear_current_tab(self):
        try:
            idx = self.side.index('current')
        except Exception:
            idx = 0
        if idx == 1:
            self.cmd_clear_console()
        else:
            self.cmd_clear_vars()

    def clear_marks(self):
        self.editor.tag_remove('cur', '1.0', 'end')
        self.editor.tag_remove('err', '1.0', 'end')

    def show_error(self, line, msg):
        self.clear_marks()
        if line:
            self.editor.tag_add('err', '%d.0' % line, '%d.end+1c' % line)
            self.editor.see('%d.0' % line)
        self._set_console('*** %s (linha %s) ***\n' % (msg, line))
        self._reveal_console()
        self.set_status('%s (linha %s)' % (msg, line))

    def start_session(self):
        src = self.editor.get('1.0', 'end-1c')
        self.clear_marks()
        try:
            self.sess = Session(src)
        except VGError as e:
            self.sess = None
            self.fill_vars(None, None)
            self.show_error(e.line, 'Erro de sintaxe: ' + e.msg)
            self.update_buttons()
            return False
        self.console_text = ''
        self._cut = 0
        self._set_console('')
        self.sess.forward()
        self.refresh()
        return True

    def cmd_step(self):
        self.running = False
        self._cancel_after()
        if self.sess is None:
            self.start_session()
            return
        s = self.sess
        if s.waiting:
            self._reveal_console()
            self.input_entry.focus_set()
            return
        s.forward()
        self.refresh()

    def cmd_back(self):
        self.running = False
        self._cancel_after()
        if self.sess is None:
            return
        self.sess.back()
        self.refresh()

    def cmd_pause(self):
        self.running = False
        self._cancel_after()
        self.update_buttons()
        if self.sess:
            self.refresh()

    def cmd_run(self):
        if self.sess is None and not self.start_session():
            return
        if self.sess.finished:
            self.cmd_restart(run=True)
            return
        self._cancel_after()
        self.running = True
        self.update_buttons()
        self._run_tick()

    def cmd_restart(self, run=False):
        self.cmd_stop(silent=True)
        if self.start_session() and run:
            self.cmd_run()

    def cmd_stop(self, silent=False):
        self.running = False
        self.resume_after_input = False
        self._cancel_after()
        self.sess = None
        self.clear_marks()
        self.fill_vars(None, None)
        self.show_input(None)
        self.update_buttons()
        if not silent:
            self.set_status('Execução encerrada. Você pode editar o código.')

    def _run_tick(self):
        self.after_id = None
        if not self.running or self.sess is None:
            return
        s = self.sess
        delay = self.speed.get()
        t0 = time.time()
        while True:
            if s.waiting:
                self.resume_after_input = True
                self.running = False
                break
            if s.finished:
                self.running = False
                break
            s.forward()
            if s.current()[0] in self.bps and s.status != 'done':
                self.running = False
                self.set_status('Parado no breakpoint (linha %d)' % s.current()[0])
                break
            if delay > 0 or time.time() - t0 > 0.03:
                break
        self.refresh()
        if self.running:
            self.after_id = self.root.after(max(1, delay), self._run_tick)

    def on_input(self, ev=None):
        s = self.sess
        if not (s and s.waiting):
            return
        text = self.input_var.get()
        self.input_var.set('')
        s.provide(text if s.status == 'input' else '')
        self.refresh()
        if self.resume_after_input:
            self.resume_after_input = False
            self.cmd_run()

    # ------------------------------------------------------------ exibição
    def show_input(self, s):
        if s is not None and s.waiting:
            if s.status == 'input':
                self.input_lbl.config(text='leia(%s)  [%s]:' % (s.pending[1], s.pending[2]))
            else:
                self.input_lbl.config(text='Pausa - pressione Enter para continuar:')
            self._show_input_row()
            if not self._input_open:       # só na primeira vez que o leia() aparece
                self._input_open = True
                self._reveal_console()
            self.input_entry.focus_set()
        else:
            self._input_open = False
            self._hide_input_row()

    def fill_vars(self, snap, prev):
        t = self.tree
        t.delete(*t.get_children())
        if snap is None:
            return
        disp = self.sess.it.disp
        frames = snap[2]
        pframes = prev[2] if prev else None
        for fi, (fname, env, cl) in enumerate(frames):
            pe = None
            if pframes is not None and fi < len(pframes) and pframes[fi][0] == fname:
                pe = pframes[fi][1]
            for k, (ty, v, dims) in env.items():
                changed = False
                if pframes is not None:
                    changed = pe is None or k not in pe or pe[k][1] != v
                t.insert('', 'end', values=(fname if fi else 'Global', disp.get(k, k), type_str(ty, dims),
                                            show_val(ty, v, dims)), tags=('chg',) if changed else ())
        if self.mobile:
            t.configure(displaycolumns=('esc', 'nome', 'tipo', 'valor') if len(frames) > 1
                        else ('nome', 'tipo', 'valor'))

    def mark_line(self, line, error):
        self.clear_marks()
        if line:
            tag = 'err' if error else 'cur'
            self.editor.tag_add(tag, '%d.0' % line, '%d.end+1c' % line)
            self.editor.see('%d.0' % line)

    def refresh(self):
        s = self.sess
        if s is None:
            self.update_buttons()
            return
        snap = s.current()
        line = snap[0]
        self.mark_line(line, s.status == 'error' and s.at_end)
        self.fill_vars(snap, s.previous())
        self._set_console(s.it.text(snap[1]))
        self.show_input(s)
        stack = ' › '.join(f[0] for f in snap[2])
        if s.at_end and s.status == 'done':
            state = 'Programa concluído'
        elif s.at_end and s.status == 'error':
            state = 'Erro de execução: %s' % s.error[1]
        elif s.waiting:
            state = 'Aguardando entrada'
        elif self.running:
            state = 'Executando...'
        elif not s.at_end:
            state = 'Histórico (você voltou no tempo)'
        else:
            state = 'Pausado'
        self.set_status('Passo %d de %d  |  linha %s  |  %s  |  %s' % (s.pos + 1, s.last + 1, line, stack, state))
        self.update_buttons()

    def update_buttons(self):
        s = self.sess

        def en(b, on):
            b.state(['!disabled'] if on else ['disabled'])
        en(self.b_back, bool(s and s.pos > s.base))
        en(self.b_step, s is None or not (s.finished or s.waiting) or s.pos < s.last)
        en(self.b_run, True)
        en(self.b_pause, self.running)
        en(self.b_stop, s is not None)
        en(self.b_restart, True)


def run_gui(path=None, mode='auto'):
    if tk is None:
        sys.stderr.write('tkinter não está disponível nesta instalação do Python.\n'
                         'Use o modo terminal: python visualg.py --cli programa.alg\n')
        return 1
    root = tk.Tk()
    App(root, path, mode)
    root.mainloop()
    return 0


# ============================================================================
#  12. PROGRAMA PRINCIPAL
# ============================================================================
def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='Interpretador de VisuAlg/Portugol com depurador que volta no tempo.')
    ap.add_argument('arquivo', nargs='?', help='arquivo .alg')
    ap.add_argument('--cli', action='store_true', help='executa no terminal, sem interface gráfica')
    ap.add_argument('--passo', action='store_true', help='depurador passo a passo no terminal')
    ap.add_argument('--semente', type=int, default=None, help='semente do gerador aleatório')
    ap.add_argument('--celular', '--mobile', dest='mobile', action='store_true',
                    help='força a interface de celular (o padrão é detectar sozinho)')
    ap.add_argument('--pc', '--desktop', dest='desktop', action='store_true',
                    help='força a interface de computador')
    a = ap.parse_args(argv)
    if a.cli or a.passo:
        if not a.arquivo:
            ap.error('informe o arquivo .alg')
        src = read_source(a.arquivo)[0]
        if a.passo:
            return cli_debug(src, a.semente)
        return run_plain(src, a.semente)
    return run_gui(a.arquivo, 'mobile' if a.mobile else 'desktop' if a.desktop else 'auto')


if __name__ == '__main__':
    sys.exit(main())
