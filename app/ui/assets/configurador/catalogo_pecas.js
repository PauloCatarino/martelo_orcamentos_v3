// GERADO por LE_CLAUDE\...\SIMULADOR_3D\construir_martelo.py — não editar aqui: a fonte é o simulador.
window.CATALOGO_PECAS = {
  "versao": 4,
  "data": "2026-12-08",
  "descricao": "Catálogo de tipos de peça do configurador (Lança Encanto). Fonte única para o simulador e para a skill martelo-configurador. Medidas em mm.",
  "variaveis": {
    "H": "Altura do artigo (volume geral)",
    "L": "Largura do artigo",
    "P": "Profundidade do artigo",
    "HM": "Altura do vão / módulo onde a peça está (estrutura: entre fundo e teto)",
    "LM": "Largura do vão / módulo (estrutura: entre laterais)",
    "PM": "Profundidade do vão / módulo (estrutura: profundidade da caixa, sem as frentes)",
    "ESP": "Espessura do material da peça (vem da Matéria-Prima)",
    "COMP": "Comprimento da peça (resultado da fórmula; usado nas regras de quantidade)",
    "LARG": "Largura da peça (resultado da fórmula; usado nas regras de quantidade)",
    "QT_PAI": "Quantidade da peça principal (regras de quantidade)",
    "PAI_COMP": "Comprimento da peça-mãe (componentes, ex.: caixa da gaveta)",
    "PAI_LARG": "Largura da peça-mãe",
    "PAI_ESP": "Espessura da peça-mãe",
    "ROD": "Simulador: altura do rodapé (0 se não houver)",
    "PES": "Simulador: altura dos pés quando não há rodapé (0 se não houver)",
    "BASE": "Simulador: altura do chão ao fundo (maior entre ROD e PES)",
    "HF": "Simulador: altura da zona das portas",
    "LF": "Simulador: largura da zona das portas",
    "LV": "Simulador: largura atribuída a cada porta (iguais ou por vão)",
    "N": "Parâmetro: número de portas / gavetas",
    "ALT": "Parâmetro: altura (gaveta, rodapé, rodateto, pés…)",
    "RECUO": "Parâmetro: recuo do rodapé em relação à frente da caixa",
    "LB": "Simulador: largura da caixa (entre remates verticais)",
    "HB": "Simulador: altura da caixa (sem base nem rodateto)",
    "RT": "Simulador: altura do rodateto (0 se não houver)",
    "ET": "Simulador: espessura do teto (0 se não houver)",
    "ZI": "Simulador: recuo do interior (costas)",
    "FL": "Parâmetro: folga lateral das frentes",
    "FC": "Parâmetro: folga em cima",
    "FB": "Parâmetro: folga em baixo",
    "<PARAM>_<OPCAO>": "Parâmetros de escolha viram 1/0 (ex.: TIPO_INSET, TIPO_ONSET) para usar em «A if COND else B»"
  },
  "funcoes": [
    "CEIL",
    "FLOOR",
    "MIN",
    "MAX",
    "A if COND else B",
    "and / or / not",
    "< <= > >= == !="
  ],
  "valueset": {
    "corpo": "PLC0035",
    "frente": "PLC0056",
    "costas": "PLC0033",
    "gaveta": "PLC0034",
    "fundo_gaveta": "PLC0033",
    "dobradica": "FER0015",
    "puxador": "FER0105",
    "pe": "FER0058",
    "varao": "FER0093",
    "suporte_varao": "FER0089",
    "suporte_prateleira": "FER0087",
    "led": "FER0144",
    "transformador": "FER0041",
    "rodape_pvc": "FER0127"
  },
  "valueset_nomes": {
    "corpo": "Corpo",
    "frente": "Frentes",
    "costas": "Costas",
    "gaveta": "Caixa de gaveta",
    "fundo_gaveta": "Fundo de gaveta",
    "dobradica": "Dobradiça",
    "puxador": "Puxador",
    "pe": "Pés",
    "varao": "Varão",
    "suporte_varao": "Suporte de varão",
    "suporte_prateleira": "Suporte de prateleira",
    "led": "Fita / calha LED",
    "transformador": "Transformador LED",
    "rodape_pvc": "Rodapé PVC"
  },
  "valueset_tipos": {
    "corpo": "PLACAS",
    "frente": "PLACAS",
    "costas": "PLACAS",
    "gaveta": "PLACAS",
    "fundo_gaveta": "PLACAS",
    "dobradica": "DOBRADICAS",
    "puxador": "PUXADOR",
    "pe": "PES",
    "varao": "SPP",
    "suporte_varao": "SUPORTE VARAO",
    "suporte_prateleira": "SUPORTE PRATELEIRA",
    "led": "ILUMINACAO",
    "transformador": "ILUMINACAO",
    "rodape_pvc": "RODAPE"
  },
  "regras": {
    "varao_preto": {
      "varao": "FER0092",
      "suporte_varao": "FER0090"
    }
  },
  "categorias": {
    "estrutura": "Estrutura do artigo",
    "frente": "Frentes",
    "interior": "Interior (dentro de uma zona)",
    "recorte": "Recortes (pilar / viga)",
    "livre": "Peças livres"
  },
  "componentes": {
    "caixa_gaveta": [
      {
        "n": "Lateral gaveta",
        "q": 2,
        "COMP": "PM - 70",
        "LARG": "ALT - 40",
        "material": "gaveta",
        "orla": "2000",
        "se": "CAIXA_M == 0 and CAIXA_C == 0"
      },
      {
        "n": "Costas gaveta",
        "q": 1,
        "COMP": "LM - 58",
        "LARG": "ALT - 60",
        "material": "gaveta",
        "orla": "2000",
        "se": "CAIXA_C == 0"
      },
      {
        "n": "Frente intermédia gaveta",
        "q": 1,
        "COMP": "LM - 58",
        "LARG": "ALT - 60",
        "material": "gaveta",
        "orla": "2000",
        "se": "CAIXA_F == 1"
      },
      {
        "n": "Fundo gaveta",
        "q": 1,
        "COMP": "LM - 58",
        "LARG": "PM - 70",
        "material": "fundo_gaveta",
        "orla": "0000",
        "se": "CAIXA_C == 0"
      },
      {
        "n": "Fundo gaveta de correr",
        "q": 1,
        "COMP": "LM - 58",
        "LARG": "PM - 70",
        "material": "fundo_gaveta",
        "orla": "2222",
        "se": "CAIXA_C == 1"
      }
    ]
  },
  "tipos": {
    "lateral": {
      "n": "Lateral",
      "cat": "estrutura",
      "forma": "placa",
      "coloc": "lateral",
      "eixos": "yzx",
      "unico_por": "lado",
      "params": {
        "lado": {
          "n": "Lado",
          "op": {
            "E": "Esquerda",
            "D": "Direita"
          },
          "def": "E"
        }
      },
      "medidas": {
        "COMP": "H - PES - RT",
        "LARG": "PM"
      },
      "material": "corpo",
      "orla": "2000",
      "vm_def": "LATERAL_2011",
      "desenho": "caixa",
      "ajuda": "Lateral do corpo, do chão (ou dos pés) ao topo",
      "variantes": [
        "2000",
        "1111",
        "2011",
        "2022",
        "2100",
        "2111",
        "2200",
        "2222"
      ],
      "vm": [
        {
          "n": "Lateral",
          "orla": "0000",
          "cod": "LATERAL_0000"
        },
        {
          "n": "Lateral [1111]",
          "orla": "1111",
          "cod": "LATERAL_1111"
        },
        {
          "n": "Lateral [2000]",
          "orla": "2000",
          "cod": "LATERAL_2000"
        },
        {
          "n": "Lateral [2011]",
          "orla": "2011",
          "cod": "LATERAL_2011"
        },
        {
          "n": "Lateral [2022]",
          "orla": "2022",
          "cod": "LATERAL_2022"
        },
        {
          "n": "Lateral [2100]",
          "orla": "2100",
          "cod": "LATERAL_2100"
        },
        {
          "n": "Lateral [2111]",
          "orla": "2111",
          "cod": "LATERAL_2111"
        },
        {
          "n": "Lateral [2222]",
          "orla": "2222",
          "cod": "LATERAL_2222"
        },
        {
          "n": "Lateral_Acabamento [2222]",
          "orla": "2222",
          "cod": "LATERAL_ACABAMENTO_2222"
        },
        {
          "n": "Costa_Acabamento [2222]",
          "orla": "2222",
          "cod": "COSTA_ACABAMENTO_2222"
        },
        {
          "n": "Fundo_Acabamento [2222]",
          "orla": "2222",
          "cod": "FUNDO_ACABAMENTO_2222"
        },
        {
          "n": "Painel_Acabamento [2222]",
          "orla": "2222",
          "cod": "PAINEL_ACABAMENTO_2222"
        },
        {
          "n": "Tampo_Acabamento [2222]",
          "orla": "2222",
          "cod": "TAMPO_ACABAMENTO_2222"
        }
      ]
    },
    "lateral_acab": {
      "n": "Lateral de acabamento",
      "cat": "estrutura",
      "forma": "placa",
      "coloc": "lateral_acab",
      "eixos": "yzx",
      "unico_por": "lado",
      "params": {
        "lado": {
          "n": "Lado",
          "op": {
            "E": "Esquerda",
            "D": "Direita"
          },
          "def": "E"
        },
        "recuo": {
          "n": "Recuo da frente",
          "def": 0
        },
        "alt": {
          "n": "Altura (0 = altura total)",
          "def": 0
        },
        "sobe": {
          "n": "Subir do chão",
          "def": 0
        }
      },
      "medidas": {
        "COMP": "H - SOBE if ALT == 0 else ALT",
        "LARG": "P - RECUO"
      },
      "material": "frente",
      "orla": "2222",
      "variantes": [
        "2000",
        "2200",
        "2222",
        "1111"
      ],
      "desenho": "caixa",
      "ajuda": "Painel solto por fora da lateral, do chão ao topo e a toda a profundidade (tapa o topo das portas). A caixa encolhe a espessura dele",
      "vm": [
        {
          "n": "Lateral_Acabamento [2222]",
          "orla": "2222",
          "cod": "LATERAL_ACABAMENTO_2222"
        },
        {
          "n": "Painel_Acabamento [2222]",
          "orla": "2222",
          "cod": "PAINEL_ACABAMENTO_2222"
        }
      ]
    },
    "teto": {
      "n": "Teto",
      "cat": "estrutura",
      "forma": "placa",
      "coloc": "teto",
      "eixos": "xzy",
      "unico": true,
      "medidas": {
        "COMP": "LM",
        "LARG": "PM"
      },
      "material": "corpo",
      "orla": "2000",
      "desenho": "caixa",
      "ajuda": "Sempre entre laterais",
      "variantes": [
        "2000",
        "0000",
        "2100",
        "2111",
        "2200",
        "2222"
      ],
      "vm": [
        {
          "n": "Teto[0000]",
          "orla": "0000",
          "cod": "TETO_0000"
        },
        {
          "n": "Teto [2000]",
          "orla": "2000",
          "cod": "TETO_2000"
        },
        {
          "n": "Teto [2100]",
          "orla": "2100",
          "cod": "TETO_2100"
        },
        {
          "n": "Teto [2111]",
          "orla": "2111",
          "cod": "TETO_2111"
        },
        {
          "n": "Teto [2200]",
          "orla": "2200",
          "cod": "TETO_2200"
        },
        {
          "n": "Teto [2222]",
          "orla": "2222",
          "cod": "TETO_2222"
        },
        {
          "n": "Tampo_Acabamento [2222]",
          "orla": "2222",
          "cod": "TAMPO_ACABAMENTO_2222"
        },
        {
          "n": "Costa_Acabamento [2222]",
          "orla": "2222",
          "cod": "COSTA_ACABAMENTO_2222"
        },
        {
          "n": "Fundo_Acabamento [2222]",
          "orla": "2222",
          "cod": "FUNDO_ACABAMENTO_2222"
        },
        {
          "n": "Lateral_Acabamento [2222]",
          "orla": "2222",
          "cod": "LATERAL_ACABAMENTO_2222"
        },
        {
          "n": "Painel_Acabamento [2222]",
          "orla": "2222",
          "cod": "PAINEL_ACABAMENTO_2222"
        }
      ]
    },
    "fundo": {
      "n": "Fundo",
      "cat": "estrutura",
      "forma": "placa",
      "coloc": "fundo",
      "eixos": "xzy",
      "unico": true,
      "params": {
        "desl": {
          "n": "Subir (+) ou descer (−) o caixote",
          "def": 0
        }
      },
      "medidas": {
        "COMP": "LM",
        "LARG": "PM"
      },
      "material": "corpo",
      "orla": "2000",
      "desenho": "caixa",
      "ajuda": "Sempre entre laterais, à altura do rodapé ou dos pés. «Subir ou descer o caixote» move o caixote todo (fundo e laterais) em relação a essa altura: serve para o acertar quando há uma guarnição ou um rodapé noutra zona, à frente dos pés",
      "variantes": [
        "2000",
        "0000",
        "2111",
        "2200",
        "2222"
      ],
      "vm": [
        {
          "n": "Fundo[0000]",
          "orla": "0000",
          "cod": "FUNDO_0000"
        },
        {
          "n": "Fundo [2000]",
          "orla": "2000",
          "cod": "FUNDO_2000"
        },
        {
          "n": "FUNDO[2000]+PES",
          "orla": "2000",
          "cod": "FUNDO[2000]+PES",
          "un": [
            "pes"
          ]
        },
        {
          "n": "Fundo [2111]",
          "orla": "2111",
          "cod": "FUNDO_2111"
        },
        {
          "n": "FUNDO[2111]+PES",
          "orla": "2111",
          "cod": "FUNDO_2111+PES",
          "un": [
            "pes"
          ]
        },
        {
          "n": "Fundo [2200]",
          "orla": "2200",
          "cod": "FUNDO_2200"
        },
        {
          "n": "FUNDO[2200]+PES",
          "orla": "2200",
          "cod": "FUNDO_2200+PES",
          "un": [
            "pes"
          ]
        },
        {
          "n": "Fundo [2222]",
          "orla": "2222",
          "cod": "FUNDO_2222"
        },
        {
          "n": "FUNDO[2222]+PES",
          "orla": "2222",
          "cod": "FUNDO_2222+PES",
          "un": [
            "pes"
          ]
        },
        {
          "n": "Fundo_Acabamento [2222]",
          "orla": "2222",
          "cod": "FUNDO_ACABAMENTO_2222"
        },
        {
          "n": "Costa_Acabamento [2222]",
          "orla": "2222",
          "cod": "COSTA_ACABAMENTO_2222"
        },
        {
          "n": "Lateral_Acabamento [2222]",
          "orla": "2222",
          "cod": "LATERAL_ACABAMENTO_2222"
        },
        {
          "n": "Painel_Acabamento [2222]",
          "orla": "2222",
          "cod": "PAINEL_ACABAMENTO_2222"
        },
        {
          "n": "Tampo_Acabamento [2222]",
          "orla": "2222",
          "cod": "TAMPO_ACABAMENTO_2222"
        }
      ]
    },
    "costas": {
      "n": "Costas",
      "cat": "estrutura",
      "forma": "placa",
      "coloc": "costas",
      "eixos": "xyz",
      "unico": true,
      "medidas": {
        "COMP": "LM + 2 * RASGO if TIPO_INSET else LB - 4",
        "LARG": "HM + 2 * RASGO if TIPO_INSET else HB - 4"
      },
      "material": "costas",
      "orla": "0000",
      "desenho": "caixa",
      "ajuda": "Inset: entre laterais, teto e fundo, em rasgo. Onset: por fora, a recobrir laterais, teto e fundo",
      "variantes": [
        "0000",
        "0022",
        "2222"
      ],
      "params": {
        "tipo": {
          "n": "Tipo",
          "op": {
            "inset": "Inset (em rasgo)",
            "onset": "Onset (por fora)"
          },
          "def": "inset"
        },
        "rasgo": {
          "n": "Rasgo (inset)",
          "def": 7.5
        },
        "recuo": {
          "n": "Recuo da traseira (inset)",
          "def": 12
        }
      },
      "vm": [
        {
          "n": "COSTA_INS+RASGO",
          "orla": "0000",
          "cod": "COSTA_INS_0000+RASGO",
          "set": {
            "tipo": "inset"
          }
        },
        {
          "n": "COSTA_INS+RASGO+PENDURAIS",
          "orla": "0000",
          "cod": "COSTA_INS_0000+RASGO+PENDURAIS",
          "set": {
            "tipo": "inset"
          },
          "un": [
            "pendural"
          ]
        },
        {
          "n": "COSTA_INS+REBAIXO_MEIA_MADEIRA",
          "orla": "0000",
          "cod": "COSTA_INS_0000+MEIA_MADEIRA",
          "set": {
            "tipo": "inset"
          }
        },
        {
          "n": "Costa_ONS [0022]",
          "orla": "0022",
          "cod": "COSTA_ONS_0022",
          "set": {
            "tipo": "onset"
          }
        },
        {
          "n": "Costa_ONS [2222]",
          "orla": "2222",
          "cod": "COSTA_ONS_2222",
          "set": {
            "tipo": "onset"
          }
        },
        {
          "n": "Costa_ONS",
          "orla": "0000",
          "cod": "COSTA_ONS_0000",
          "set": {
            "tipo": "onset"
          }
        },
        {
          "n": "Costa_Acabamento [2222]",
          "orla": "2222",
          "cod": "COSTA_ACABAMENTO_2222"
        },
        {
          "n": "Fundo_Acabamento [2222]",
          "orla": "2222",
          "cod": "FUNDO_ACABAMENTO_2222"
        },
        {
          "n": "Lateral_Acabamento [2222]",
          "orla": "2222",
          "cod": "LATERAL_ACABAMENTO_2222"
        },
        {
          "n": "Painel_Acabamento [2222]",
          "orla": "2222",
          "cod": "PAINEL_ACABAMENTO_2222"
        },
        {
          "n": "Tampo_Acabamento [2222]",
          "orla": "2222",
          "cod": "TAMPO_ACABAMENTO_2222"
        }
      ]
    },
    "rodape": {
      "n": "Rodapé (placa)",
      "cat": "estrutura",
      "forma": "placa",
      "coloc": "rodape",
      "eixos": "xyz",
      "grupo_unico": "base",
      "params": {
        "alt": {
          "n": "Altura",
          "def": 75
        },
        "recuo": {
          "n": "Recuo da frente",
          "def": 0
        },
        "pos": {
          "n": "Onde",
          "op": {
            "F": "Frente",
            "E": "Lado esq.",
            "D": "Lado dir.",
            "T": "Trás"
          },
          "def": "F"
        },
        "deitado": {
          "n": "Rodar 90°",
          "op": {
            "N": "Ao alto",
            "S": "Deitado"
          },
          "def": "N"
        },
        "frente_pes": {
          "n": "Com pés por trás",
          "op": {
            "N": "Levanta o móvel",
            "S": "À frente dos pés"
          },
          "def": "N"
        },
        "sobe": {
          "n": "Subir do chão",
          "def": 0
        }
      },
      "medidas": {
        "COMP": "LM",
        "LARG": "ALT - 2"
      },
      "material": "corpo",
      "orla": "2200",
      "desenho": "caixa",
      "ajuda": "Placa por baixo do fundo, alinhada com a frente. Pode ir para um lado ou para trás (um por posição) e rodar 90°. «À frente dos pés»: não levanta o móvel, fica só a tapar os pés dos módulos",
      "variantes": [
        "2000",
        "0000"
      ],
      "unico_por": "pos",
      "vm": [
        {
          "n": "Rodapé[0000]",
          "orla": "0000",
          "cod": "RODAPE_0000"
        },
        {
          "n": "Rodapé[2200]",
          "orla": "2200",
          "cod": "RODAPE_2200"
        },
        {
          "n": "Rodapé[2222]",
          "orla": "2222",
          "cod": "RODAPE_2222"
        },
        {
          "n": "Guarnição Produzida[2222]",
          "orla": "2222",
          "cod": "GUARNICAO_PRODUZIDA_2222"
        }
      ]
    },
    "rodape_pvc": {
      "n": "Rodapé PVC",
      "cat": "estrutura",
      "forma": "barra",
      "coloc": "rodape_pvc",
      "eixos": "xyz",
      "unico": true,
      "grupo_unico": "base",
      "params": {
        "alt": {
          "n": "Altura",
          "def": 100
        },
        "recuo": {
          "n": "Recuo da frente",
          "def": 0
        },
        "frente_pes": {
          "n": "Com pés por trás",
          "op": {
            "N": "Levanta o móvel",
            "S": "À frente dos pés"
          },
          "def": "N"
        },
        "sobe": {
          "n": "Subir do chão",
          "def": 0
        }
      },
      "medidas": {
        "COMP": "L"
      },
      "ferragens": [
        {
          "grupo": "rodape_pvc",
          "n": "Rodapé PVC",
          "tipo_mp": "RODAPE",
          "vs": "rodape_pvc",
          "qtd": "COMP / 1000"
        },
        {
          "grupo": "grampa",
          "n": "Grampas de rodapé",
          "tipo_mp": "PES",
          "ref": "FER0062",
          "qtd": "CEIL(COMP / 600) + 1"
        }
      ],
      "desenho": "barra_escura",
      "ajuda": "Perfil PVC ao metro (ML). «À frente dos pés»: não levanta o móvel, fica só a tapar os pés dos módulos"
    },
    "pes": {
      "n": "Pés",
      "cat": "estrutura",
      "forma": "acessorio",
      "coloc": "pes",
      "unico": true,
      "grupo_unico": "base_pes",
      "params": {
        "auto": {
          "n": "Altura dos pés",
          "op": {
            "S": "A da ferragem (Comp MP)",
            "N": "Escrita à mão"
          },
          "def": "S"
        },
        "alt": {
          "n": "Altura à mão",
          "def": 100
        },
        "fora": {
          "n": "Posição",
          "op": {
            "N": "Dentro do volume",
            "S": "Por fora (abaixo)"
          },
          "def": "N"
        }
      },
      "medidas": {
        "COMP": "L"
      },
      "ferragens": [
        {
          "grupo": "pe",
          "n": "Pés niveladores",
          "tipo_mp": "PES",
          "vs": "pe",
          "qtd": "4 if COMP <= 1000 else 6",
          "por": "conjunto"
        }
      ],
      "desenho": "pe",
      "ajuda": "Pés por baixo do fundo; a quantidade segue a regra (4 até 1000 mm, depois 6). A altura é a da ferragem escolhida (campo «Comp MP» das Matérias-Primas) ou a escrita à mão. «Dentro do volume»: a caixa sobe a altura dos pés. «Por fora»: a caixa ocupa o volume todo e os pés ficam abaixo dele"
    },
    "rodateto": {
      "n": "Rodateto",
      "cat": "estrutura",
      "forma": "placa",
      "coloc": "rodateto",
      "eixos": "xyz",
      "params": {
        "alt": {
          "n": "Altura",
          "def": 70
        },
        "recuo": {
          "n": "Recuo da frente",
          "def": 0
        },
        "pos": {
          "n": "Onde",
          "op": {
            "F": "Frente",
            "E": "Lado esq.",
            "D": "Lado dir.",
            "T": "Trás"
          },
          "def": "F"
        },
        "deitado": {
          "n": "Rodar 90°",
          "op": {
            "N": "Ao alto",
            "S": "Deitado"
          },
          "def": "N"
        }
      },
      "medidas": {
        "COMP": "LB",
        "LARG": "ALT"
      },
      "material": "frente",
      "orla": "2200",
      "desenho": "caixa",
      "ajuda": "Remate por cima do teto, alinhado com a frente. Pode ir para um lado ou para trás (um por posição) e rodar 90°",
      "variantes": [
        "2000",
        "2222"
      ],
      "unico_por": "pos",
      "vm": [
        {
          "n": "Rodateto[0000]",
          "orla": "0000",
          "cod": "RODATETO_0000"
        },
        {
          "n": "Rodateto[2200]",
          "orla": "2200",
          "cod": "RODATETO_2200"
        },
        {
          "n": "Rodateto[2222]",
          "orla": "2222",
          "cod": "RODATETO_2222"
        },
        {
          "n": "Guarnição Produzida[2222]",
          "orla": "2222",
          "cod": "GUARNICAO_PRODUZIDA_2222"
        }
      ]
    },
    "remate_v": {
      "n": "Remate vertical",
      "cat": "estrutura",
      "forma": "placa",
      "coloc": "remate_v",
      "eixos": "yxz",
      "unico_por": "lado",
      "params": {
        "lado": {
          "n": "Lado",
          "op": {
            "E": "Esquerda",
            "D": "Direita"
          },
          "def": "E"
        },
        "lr": {
          "n": "Largura",
          "def": 100
        },
        "recuo": {
          "n": "Recuo da frente",
          "def": 0
        },
        "rodar": {
          "n": "Posição",
          "op": {
            "N": "De frente",
            "S": "Rodado 90° (de lado)"
          },
          "def": "S"
        },
        "alt": {
          "n": "Altura (0 = altura total)",
          "def": 0
        },
        "sobe": {
          "n": "Subir do chão",
          "def": 0
        }
      },
      "medidas": {
        "COMP": "H - SOBE if ALT == 0 else ALT",
        "LARG": "LR"
      },
      "material": "frente",
      "orla": "2000",
      "variantes": [
        "2000",
        "2222"
      ],
      "desenho": "caixa",
      "ajuda": "Remate entre o móvel e a parede. De frente ocupa a largura dele; rodado 90° fica de lado e só ocupa a espessura",
      "vm": [
        {
          "n": "Enchimento Guarnição[0000]",
          "orla": "0000",
          "cod": "ENCHIMENTO_GUARNICAO_0000"
        },
        {
          "n": "Enchimento Guarnição[2000]",
          "orla": "2000",
          "cod": "ENCHIMENTO_GUARNICAO_2000"
        },
        {
          "n": "Enchimento Guarnição[2222]",
          "orla": "2222",
          "cod": "ENCHIMENTO_GUARNICAO_2222"
        },
        {
          "n": "Guarnição Compra L",
          "orla": "0000",
          "cod": "GUARNICAO_COMPRA_L"
        },
        {
          "n": "Guarnição Produzida[2222]",
          "orla": "2222",
          "cod": "GUARNICAO_PRODUZIDA_2222"
        },
        {
          "n": "Remate Vertical[2220]",
          "orla": "2220",
          "cod": "REMATE_VERTICAL_2220"
        },
        {
          "n": "Remate Vertical[2222]",
          "orla": "2222",
          "cod": "REMATE_VERTICAL_2222"
        }
      ]
    },
    "guarnicao": {
      "n": "Guarnição",
      "cat": "estrutura",
      "forma": "placa",
      "coloc": "guarnicao",
      "eixos": "yxz",
      "unico_por": "pos",
      "params": {
        "pos": {
          "n": "Onde",
          "op": {
            "E": "Esquerda",
            "D": "Direita",
            "C": "Cima",
            "B": "Baixo"
          },
          "def": "E"
        },
        "lg": {
          "n": "Largura da frente (0 = a do artigo)",
          "def": 70
        },
        "aba": {
          "n": "Aba para trás (faz o «L»)",
          "op": {
            "D": "Enchimento [2200]",
            "S": "Enchimento [2000]",
            "C": "Enchimento [0000]",
            "N": "Sem aba"
          },
          "def": "D"
        },
        "la": {
          "n": "Largura da aba",
          "def": 75
        },
        "alt": {
          "n": "Comprimento (0 = total)",
          "def": 0
        },
        "sobe": {
          "n": "Afastar do início (chão / esquerda)",
          "def": 0
        },
        "recuo": {
          "n": "Recuo da frente",
          "def": 0
        }
      },
      "medidas": {
        "COMP": "GC",
        "LARG": "GL"
      },
      "material": "frente",
      "orla": "2222",
      "vm_def": "GUARNICAO_PRODUZIDA_2222",
      "aba_cod": {
        "D": "ENCHIMENTO_GUARNICAO_2200",
        "S": "ENCHIMENTO_GUARNICAO_2000",
        "C": "ENCHIMENTO_GUARNICAO_0000"
      },
      "compra": "GUARNICAO_COMPRA_L",
      "aba_compra": 25,
      "desenho": "caixa",
      "ajuda": "Guarnição em «L»: a frente tapa a folga entre o móvel e a parede e fica sempre à frente das outras peças; a aba (enchimento) vai para trás, do lado de dentro (encostada ao móvel). Esquerda e direita vão de cima a baixo; cima e baixo ficam entre elas. Produzida = 2 peças (guarnição + enchimento); de compra = barra em L, à unidade",
      "ferragens": [
        {
          "grupo": "guarnicao_l",
          "n": "Guarnição de compra em L (barra)",
          "tipo_mp": "ACESSORIOS",
          "se": "COMPRA_L",
          "barra": {
            "chave": "FERRAGEM_GUARNICAO_COMPRA_L",
            "ref": "FER0136",
            "esp": "12 if POS_C or POS_B else 15"
          },
          "qtd": "CEIL(COMP / BARRA) if BARRA > 0 else 1"
        }
      ],
      "vm": [
        {
          "n": "Enchimento Guarnição[0000]",
          "orla": "0000",
          "cod": "ENCHIMENTO_GUARNICAO_0000"
        },
        {
          "n": "Enchimento Guarnição[2000]",
          "orla": "2000",
          "cod": "ENCHIMENTO_GUARNICAO_2000"
        },
        {
          "n": "Enchimento Guarnição[2222]",
          "orla": "2222",
          "cod": "ENCHIMENTO_GUARNICAO_2222"
        },
        {
          "n": "Guarnição Compra L",
          "orla": "0000",
          "cod": "GUARNICAO_COMPRA_L"
        },
        {
          "n": "Guarnição Produzida[2222]",
          "orla": "2222",
          "cod": "GUARNICAO_PRODUZIDA_2222"
        },
        {
          "n": "Remate Vertical[2220]",
          "orla": "2220",
          "cod": "REMATE_VERTICAL_2220"
        },
        {
          "n": "Remate Vertical[2222]",
          "orla": "2222",
          "cod": "REMATE_VERTICAL_2222"
        },
        {
          "n": "Rodapé[0000]",
          "orla": "0000",
          "cod": "RODAPE_0000"
        },
        {
          "n": "Rodapé[2200]",
          "orla": "2200",
          "cod": "RODAPE_2200"
        },
        {
          "n": "Rodapé[2222]",
          "orla": "2222",
          "cod": "RODAPE_2222"
        },
        {
          "n": "Rodateto[0000]",
          "orla": "0000",
          "cod": "RODATETO_0000"
        },
        {
          "n": "Rodateto[2200]",
          "orla": "2200",
          "cod": "RODATETO_2200"
        },
        {
          "n": "Rodateto[2222]",
          "orla": "2222",
          "cod": "RODATETO_2222"
        }
      ]
    },
    "guarnicao_aba": {
      "n": "Enchimento da guarnição",
      "cat": "interno",
      "forma": "placa",
      "coloc": "guarnicao_aba",
      "eixos": "yzx",
      "medidas": {
        "COMP": "GC",
        "LARG": "GL"
      },
      "material": "corpo",
      "orla": "2000",
      "desenho": "caixa",
      "ajuda": "Aba de trás da guarnição em «L» (peça «Enchimento Guarnição» da Biblioteca)",
      "vm": [
        {
          "n": "Enchimento Guarnição[0000]",
          "orla": "0000",
          "cod": "ENCHIMENTO_GUARNICAO_0000"
        },
        {
          "n": "Enchimento Guarnição[2000]",
          "orla": "2000",
          "cod": "ENCHIMENTO_GUARNICAO_2000"
        },
        {
          "n": "Enchimento Guarnição[2200]",
          "orla": "2200",
          "cod": "ENCHIMENTO_GUARNICAO_2200"
        },
        {
          "n": "Enchimento Guarnição[2222]",
          "orla": "2222",
          "cod": "ENCHIMENTO_GUARNICAO_2222"
        }
      ]
    },
    "portas": {
      "n": "Portas de abrir",
      "cat": "frente",
      "forma": "placa",
      "coloc": "portas",
      "eixos": "yxz",
      "unico": true,
      "grupo_unico": "frente_portas",
      "params": {
        "n": {
          "n": "N.º de portas",
          "def": 2,
          "min": 1,
          "max": 8
        },
        "dist": {
          "n": "Distribuição",
          "op": {
            "iguais": "Iguais",
            "vao": "Por vão"
          },
          "def": "iguais"
        },
        "dob": {
          "n": "Dobradiças (1 porta)",
          "op": {
            "E": "À esquerda",
            "D": "À direita"
          },
          "def": "E"
        },
        "cobre_b": {
          "n": "Em baixo",
          "op": {
            "N": "Acima do rodapé",
            "S": "Cobre o rodapé"
          },
          "def": "N"
        },
        "cobre_c": {
          "n": "Em cima",
          "op": {
            "N": "Abaixo do rodateto",
            "S": "Cobre o rodateto"
          },
          "def": "N"
        },
        "fl": {
          "n": "Folga lateral",
          "def": 1.5
        },
        "fc": {
          "n": "Folga em cima",
          "def": 10
        },
        "fb": {
          "n": "Folga em baixo",
          "def": 10
        }
      },
      "medidas": {
        "COMP": "HF - FB - FC",
        "LARG": "LV - 2 * FL"
      },
      "material": "frente",
      "orla": "2222",
      "ferragens": [
        {
          "grupo": "dobradica",
          "n": "Dobradiças",
          "tipo_mp": "DOBRADICAS",
          "vs": "dobradica",
          "qtd": "2 if COMP <= 900 else 3 if COMP <= 1600 else 4 if COMP <= 2200 else 5"
        },
        {
          "grupo": "puxador",
          "n": "Puxador",
          "tipo_mp": "PUXADOR",
          "vs": "puxador",
          "qtd": "1"
        }
      ],
      "desenho": "porta",
      "ajuda": "Cobrem a frente acima do rodapé (ou das gavetas exteriores)",
      "variantes": [
        "2222",
        "1111"
      ],
      "vm": [
        {
          "n": "PORTA SIMPLES[2222]",
          "orla": "2222",
          "cod": "PORTA_SIMPLES",
          "on": [],
          "off": [
            "dobradica",
            "puxador"
          ]
        },
        {
          "n": "PORTA SIMPLES[2222]+DOBRADICA",
          "orla": "2222",
          "cod": "PORTA_SIMPLES+DOBRADICA",
          "on": [
            "dobradica"
          ],
          "off": [
            "puxador"
          ]
        },
        {
          "n": "PORTA SIMPLES[2222]+DOBRADICA+PUXADOR",
          "orla": "2222",
          "cod": "PORTA_SIMPLES+DOBRADICA+PUXADOR",
          "on": [
            "dobradica",
            "puxador"
          ],
          "off": []
        }
      ]
    },
    "portas_correr": {
      "n": "Portas de correr",
      "chave_material": "MATERIAL_PORTAS_CORRER",
      "cat": "frente",
      "forma": "placa",
      "coloc": "portas_correr",
      "eixos": "yxz",
      "unico": true,
      "grupo_unico": "frente_portas",
      "params": {
        "n": {
          "n": "N.º de portas",
          "def": 2,
          "min": 2,
          "max": 4
        },
        "sis": {
          "n": "Sistema",
          "op": {
            "F2": "Emuca FLOW 2 (calhas embutidas)"
          },
          "def": "F2"
        },
        "sob": {
          "n": "Sobreposição entre portas",
          "def": 20,
          "min": 0,
          "max": 60
        },
        "pux": {
          "n": "Puxador",
          "op": {
            "N": "Sem puxador",
            "E": "Puxador de embutir",
            "C": "Calha puxador (Wave / Style)"
          },
          "def": "N"
        },
        "aro": {
          "n": "Aro à volta das portas",
          "op": {
            "N": "Sem aro",
            "S": "Com aro (rodapé e rodateto)",
            "G": "Com aro e guarnição «L» em cima e em baixo"
          },
          "def": "N"
        },
        "est": {
          "n": "Esticadores de porta",
          "op": {
            "A": "Pela regra",
            "S": "Com esticadores",
            "N": "Sem esticadores"
          },
          "def": "A"
        },
        "cu": {
          "n": "Calha U na porta (reforço dos rodízios)",
          "op": {
            "A": "Pela regra",
            "N": "Sem",
            "C": "Em cima",
            "B": "Em baixo",
            "CB": "Cima e baixo"
          },
          "def": "A"
        }
      },
      "medidas": {
        "COMP": "HI - DH",
        "LARG": "(LI + SOB * (N - 1)) / N"
      },
      "material": "frente",
      "orla": "2222",
      "ferragens": [
        {
          "grupo": "puxador",
          "n": "Puxador de embutir",
          "tipo_mp": "PUXADOR",
          "vs": "@SISTEMA_CORRER_PUXADOR",
          "filtro": "^PUXADOR",
          "senao": "puxador",
          "qtd": "N",
          "por": "conjunto",
          "se": "PUX_E"
        },
        {
          "grupo": "calha_puxador",
          "n": "Calha puxador (Wave / Style)",
          "tipo_mp": "ROUPEIROS CORRER",
          "vs": "@SISTEMA_CORRER_PUXADOR",
          "filtro": "!^PUXADOR",
          "qtd": "N*2",
          "por": "conjunto",
          "se": "PUX_C"
        },
        {
          "grupo": "esticador",
          "n": "Esticador de porta",
          "tipo_mp": "ROUPEIROS CORRER",
          "escolha": [
            {
              "se": "COMP >= 2390",
              "ref": "FER0211"
            },
            {
              "ref": "FER0210"
            }
          ],
          "qtd": "N * (1 if LARG <= 600 else 2)",
          "por": "conjunto",
          "se": "EST_S or (EST_A and not PUX_C)"
        },
        {
          "grupo": "calha_u_sup",
          "n": "Calha U em cima da porta",
          "tipo_mp": "ROUPEIROS CORRER",
          "vs": "@SISTEMA_CORRER_CALHA_U",
          "qtd": "N * LARG / 1000",
          "por": "conjunto",
          "se": "CU_C or CU_CB or (CU_A and (CUS or PUX_C))"
        },
        {
          "grupo": "calha_u_inf",
          "n": "Calha U em baixo da porta",
          "tipo_mp": "ROUPEIROS CORRER",
          "vs": "@SISTEMA_CORRER_CALHA_U",
          "qtd": "N * LARG / 1000",
          "por": "conjunto",
          "se": "CU_B or CU_CB or (CU_A and (CUI or PUX_C))"
        }
      ],
      "desenho": "porta_correr",
      "ajuda": "Portas a correr dentro do móvel, em 2 calhas em cima e 2 em baixo; a 1.ª porta fica à frente e a 2.ª atrás. O interior fica cerca de 68 mm menos fundo com portas de 19 mm (62 mm com portas de 16). Calhas, rodízios, amortecedores (FLOW 2: 1 conjunto por calha de cima), puxador, esticadores e calha U vão para o custeio; o puxador, os esticadores e a calha U escolhem-se em «Ferragens (pela regra, editáveis)». Esticadores pela regra: 1 por porta até 600 mm de largura, 2 acima disso; não entram com a calha puxador. Calha U pela regra: em baixo com o rodízio FER0056, em cima com o FER0055; com a calha puxador Wave / Style, sempre em cima e em baixo.«Com aro»: um remate vertical de 20 mm de cada lado, o caixote fica entre eles e as portas correm à frente dele, entre o rodapé e o rodateto, com um enchimento por baixo e outro por cima onde entram as calhas.",
      "variantes": [
        "2222"
      ]
    },
    "gavetas_ext": {
      "n": "Gavetas exteriores",
      "cat": "frente",
      "forma": "placa",
      "coloc": "gavetas_ext",
      "eixos": "xyz",
      "unico": true,
      "params": {
        "n": {
          "n": "N.º de gavetas",
          "def": 3,
          "min": 1,
          "max": 8
        },
        "alt": {
          "n": "Altura da frente (0 = repartir)",
          "def": 190
        },
        "fl": {
          "n": "Folga lateral",
          "def": 1.5
        },
        "fv": {
          "n": "Folga entre frentes",
          "def": 3
        },
        "caixa": {
          "n": "Caixa da gaveta",
          "op": {
            "N": "Madeira",
            "F": "Madeira + frente interm.",
            "M": "Lateral metálica",
            "C": "De correr (frente + fundo)"
          },
          "def": "N"
        }
      },
      "medidas": {
        "COMP": "LF - 2 * FL",
        "LARG": "ALT - FV"
      },
      "material": "frente",
      "orla": "2222",
      "componentes": "caixa_gaveta",
      "ferragens": [
        {
          "grupo": "corredica",
          "n": "Corrediças (par)",
          "tipo_mp": "CORREDICAS",
          "qtd": "1",
          "escolha": [
            {
              "se": "CAIXA_M == 1 and ALT >= 200",
              "ref": "FER0029"
            },
            {
              "se": "CAIXA_M == 1",
              "ref": "FER0028"
            },
            {
              "se": "PM >= 520",
              "ref": "FER0006"
            },
            {
              "se": "PM >= 470",
              "ref": "FER0005"
            },
            {
              "se": "PM >= 420",
              "ref": "FER0004"
            },
            {
              "ref": "FER0003"
            }
          ]
        },
        {
          "grupo": "puxador",
          "n": "Puxador",
          "tipo_mp": "PUXADOR",
          "vs": "puxador",
          "qtd": "1"
        }
      ],
      "desenho": "gaveta",
      "ajuda": "Gavetas em baixo, a toda a largura; as portas ficam por cima. Caixa em madeira, com frente intermédia, ou de lateral metálica (vem com a corrediça)",
      "variantes": [
        "2222",
        "1111"
      ],
      "vm": [
        {
          "n": "GAVETA LATERAIS METALICAS+PUXADOR",
          "orla": "2222",
          "cod": "GAVETA_LATERAIS_METALICAS+PUXADOR",
          "set": {
            "caixa": "M"
          },
          "on": [
            "puxador"
          ]
        },
        {
          "n": "GAVETA LATERAIS METALICAS",
          "orla": "2222",
          "cod": "GAVETA_LATERAIS_METALICAS",
          "set": {
            "caixa": "M"
          },
          "off": [
            "puxador"
          ]
        },
        {
          "n": "GAVETA CAIXA MADEIRA+PUXADOR",
          "orla": "2222",
          "cod": "GAVETA_CAIXA_MADEIRA+PUXADOR",
          "set": {
            "caixa": "N"
          },
          "on": [
            "puxador"
          ]
        },
        {
          "n": "GAVETA CAIXA MADEIRA",
          "orla": "2222",
          "cod": "GAVETA_CAIXA_MADEIRA",
          "set": {
            "caixa": "N"
          },
          "off": [
            "puxador"
          ]
        },
        {
          "n": "GAVETA DE CORRER+PUXADOR",
          "orla": "2222",
          "cod": "GAVETA_CORRER+PUXADOR",
          "set": {
            "caixa": "C"
          },
          "on": [
            "puxador"
          ]
        },
        {
          "n": "GAVETA DE CORRER",
          "orla": "2222",
          "cod": "GAVETA_CORRER",
          "set": {
            "caixa": "C"
          },
          "off": [
            "puxador"
          ]
        }
      ]
    },
    "prateleira": {
      "n": "Prateleira",
      "cat": "interior",
      "forma": "placa",
      "coloc": "vao",
      "eixos": "xzy",
      "medidas": {
        "COMP": "LM - 2",
        "LARG": "PM - 1"
      },
      "material": "corpo",
      "orla": "2111",
      "ferragens": [
        {
          "grupo": "suporte",
          "n": "Suportes",
          "tipo_mp": "SUPORTE PRATELEIRA",
          "vs": "suporte_prateleira",
          "qtd": "4"
        }
      ],
      "minVao": 60,
      "desenho": "caixa",
      "ajuda": "Prateleira móvel com 4 suportes",
      "variantes": [
        "2000",
        "2111",
        "2222",
        "1000",
        "1111"
      ],
      "vm": [
        {
          "n": "PRAT_AMOV[2111]+SUP_PRAT",
          "orla": "2111",
          "cod": "PRAT_AMOV[2111]+SUP_PRAT",
          "on": [
            "suporte"
          ],
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "PRAT_AMOV[2111]+SUP_PRAT+VARAO+SUP_VARAO",
          "orla": "2111",
          "cod": "PRAT_AMOV[2111]+SUP_PRAT+VARAO+SUP_VARAO",
          "on": [
            "suporte"
          ],
          "set": {
            "varao": "S"
          }
        },
        {
          "n": "Prat_Amov [2111]",
          "orla": "2111",
          "cod": "PRAT_AMOV[2111]",
          "off": [
            "suporte"
          ],
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Prat_Amov [2000]",
          "orla": "2000",
          "cod": "PRAT_AMOV[2000]",
          "off": [
            "suporte"
          ],
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Prat_Amov [2222]",
          "orla": "2222",
          "cod": "PRAT_AMOV[2222]",
          "off": [
            "suporte"
          ],
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Painel_Acabamento [2222]",
          "orla": "2222",
          "cod": "PAINEL_ACABAMENTO_2222",
          "off": [
            "suporte"
          ],
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Costa_Acabamento [2222]",
          "orla": "2222",
          "cod": "COSTA_ACABAMENTO_2222",
          "off": [
            "suporte"
          ],
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Fundo_Acabamento [2222]",
          "orla": "2222",
          "cod": "FUNDO_ACABAMENTO_2222",
          "off": [
            "suporte"
          ],
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Lateral_Acabamento [2222]",
          "orla": "2222",
          "cod": "LATERAL_ACABAMENTO_2222",
          "off": [
            "suporte"
          ],
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Tampo_Acabamento [2222]",
          "orla": "2222",
          "cod": "TAMPO_ACABAMENTO_2222",
          "off": [
            "suporte"
          ],
          "set": {
            "varao": "N"
          }
        }
      ],
      "params": {
        "varao": {
          "n": "Varão por baixo",
          "op": {
            "N": "Não",
            "S": "Sim"
          },
          "def": "N"
        },
        "led": {
          "n": "LED por baixo",
          "op": {
            "N": "Não",
            "S": "Sim"
          },
          "def": "N"
        },
        "led_pos": {
          "n": "LED: profundidade (frente:trás)",
          "def": "50mm:1",
          "txt": true,
          "ajuda": "Regra do divisor, como na fita LED: 1:1 = a meio · 0:1 = encostada à frente · 1:0 = encostada atrás · 75mm:1 = a 75 mm da frente",
          "atalhos": [
            "1:1",
            "50mm:1",
            "0:1",
            "1:0"
          ]
        }
      }
    },
    "prateleira_fixa": {
      "n": "Prateleira fixa",
      "cat": "interior",
      "forma": "placa",
      "coloc": "divisao_h",
      "eixos": "xzy",
      "medidas": {
        "COMP": "LM",
        "LARG": "PM - 2"
      },
      "material": "corpo",
      "orla": "2000",
      "desenho": "caixa",
      "ajuda": "Divide o vão na horizontal (onde a largar)",
      "variantes": [
        "2000",
        "2111",
        "2200",
        "2222"
      ],
      "vm": [
        {
          "n": "PRAT. FIXA [2000] + VARAO + SUPORTE VARAO",
          "orla": "2000",
          "cod": "PRAT_FIXA[2000]+VARAO+SUP_VARAO",
          "set": {
            "varao": "S"
          }
        },
        {
          "n": "Prateleira Fixa [0000]",
          "orla": "0000",
          "cod": "PRAT_FIXA[0000]",
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Prat_Fixa [2000]",
          "orla": "2000",
          "cod": "PRATELEIRA FIXA 2000",
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Prat_Fixa [2111]",
          "orla": "2111",
          "cod": "PRAT_FIXA[2111]",
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Prat_Fixa [2222]",
          "orla": "2222",
          "cod": "PRAT_FIXA[2222]",
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Painel_Acabamento [2222]",
          "orla": "2222",
          "cod": "PAINEL_ACABAMENTO_2222",
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Costa_Acabamento [2222]",
          "orla": "2222",
          "cod": "COSTA_ACABAMENTO_2222",
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Fundo_Acabamento [2222]",
          "orla": "2222",
          "cod": "FUNDO_ACABAMENTO_2222",
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Lateral_Acabamento [2222]",
          "orla": "2222",
          "cod": "LATERAL_ACABAMENTO_2222",
          "set": {
            "varao": "N"
          }
        },
        {
          "n": "Tampo_Acabamento [2222]",
          "orla": "2222",
          "cod": "TAMPO_ACABAMENTO_2222",
          "set": {
            "varao": "N"
          }
        }
      ],
      "params": {
        "varao": {
          "n": "Varão por baixo",
          "op": {
            "N": "Não",
            "S": "Sim"
          },
          "def": "N"
        },
        "led": {
          "n": "LED por baixo",
          "op": {
            "N": "Não",
            "S": "Sim"
          },
          "def": "N"
        },
        "led_pos": {
          "n": "LED: profundidade (frente:trás)",
          "def": "50mm:1",
          "txt": true,
          "ajuda": "Regra do divisor, como na fita LED: 1:1 = a meio · 0:1 = encostada à frente · 1:0 = encostada atrás · 75mm:1 = a 75 mm da frente",
          "atalhos": [
            "1:1",
            "50mm:1",
            "0:1",
            "1:0"
          ]
        }
      }
    },
    "divisoria": {
      "n": "Divisória",
      "cat": "interior",
      "forma": "placa",
      "coloc": "divisao_v",
      "eixos": "yzx",
      "medidas": {
        "COMP": "HM",
        "LARG": "PM - 2"
      },
      "material": "corpo",
      "orla": "2000",
      "desenho": "caixa",
      "ajuda": "Divide o vão na vertical (onde a largar)",
      "variantes": [
        "2000",
        "2200",
        "2222"
      ],
      "vm": [
        {
          "n": "Divisoria [2000]",
          "orla": "2000",
          "cod": "DIVISORIA_2000"
        },
        {
          "n": "Lateral",
          "orla": "0000",
          "cod": "LATERAL_0000"
        },
        {
          "n": "Lateral [1111]",
          "orla": "1111",
          "cod": "LATERAL_1111"
        },
        {
          "n": "Lateral [2000]",
          "orla": "2000",
          "cod": "LATERAL_2000"
        },
        {
          "n": "Lateral [2011]",
          "orla": "2011",
          "cod": "LATERAL_2011"
        },
        {
          "n": "Lateral [2022]",
          "orla": "2022",
          "cod": "LATERAL_2022"
        },
        {
          "n": "Lateral [2100]",
          "orla": "2100",
          "cod": "LATERAL_2100"
        },
        {
          "n": "Lateral [2111]",
          "orla": "2111",
          "cod": "LATERAL_2111"
        },
        {
          "n": "Lateral [2222]",
          "orla": "2222",
          "cod": "LATERAL_2222"
        },
        {
          "n": "Lateral_Acabamento [2222]",
          "orla": "2222",
          "cod": "LATERAL_ACABAMENTO_2222"
        },
        {
          "n": "Costa_Acabamento [2222]",
          "orla": "2222",
          "cod": "COSTA_ACABAMENTO_2222"
        },
        {
          "n": "Fundo_Acabamento [2222]",
          "orla": "2222",
          "cod": "FUNDO_ACABAMENTO_2222"
        },
        {
          "n": "Painel_Acabamento [2222]",
          "orla": "2222",
          "cod": "PAINEL_ACABAMENTO_2222"
        },
        {
          "n": "Tampo_Acabamento [2222]",
          "orla": "2222",
          "cod": "TAMPO_ACABAMENTO_2222"
        }
      ]
    },
    "divisao_p": {
      "n": "Painel divisor (profundidade)",
      "cat": "interior",
      "forma": "placa",
      "coloc": "divisao_p",
      "eixos": "xyz",
      "medidas": {
        "COMP": "LM",
        "LARG": "HM"
      },
      "material": "corpo",
      "orla": "2000",
      "variantes": [
        "2000",
        "2222"
      ],
      "desenho": "caixa",
      "ajuda": "Divide a zona em profundidade (frente / trás)",
      "vm": [
        {
          "n": "Painel[0000]",
          "orla": "0000",
          "cod": "PAINEL_0000"
        },
        {
          "n": "Painel [2000]",
          "orla": "2000",
          "cod": "PAINEL_2000"
        },
        {
          "n": "Painel [2020]",
          "orla": "2020",
          "cod": "PAINEL_2020"
        },
        {
          "n": "Painel [2022]",
          "orla": "2022",
          "cod": "PAINEL_2022"
        },
        {
          "n": "Painel [2200]",
          "orla": "2200",
          "cod": "PAINEL_2200"
        },
        {
          "n": "Painel [2220]",
          "orla": "2220",
          "cod": "PAINEL_2220"
        },
        {
          "n": "Painel [2222]",
          "orla": "2222",
          "cod": "PAINEL_2222"
        }
      ]
    },
    "gaveta_int": {
      "n": "Gaveta interior",
      "cat": "interior",
      "forma": "placa",
      "coloc": "vao",
      "eixos": "xyz",
      "params": {
        "alt": {
          "n": "Altura da frente",
          "def": 180
        },
        "caixa": {
          "n": "Caixa da gaveta",
          "op": {
            "N": "Madeira",
            "F": "Madeira + frente interm.",
            "M": "Lateral metálica",
            "C": "De correr (frente + fundo)"
          },
          "def": "N"
        }
      },
      "medidas": {
        "COMP": "LM - 6",
        "LARG": "ALT"
      },
      "material": "corpo",
      "orla": "2222",
      "componentes": "caixa_gaveta",
      "ferragens": [
        {
          "grupo": "corredica",
          "n": "Corrediças (par)",
          "tipo_mp": "CORREDICAS",
          "qtd": "1",
          "escolha": [
            {
              "se": "CAIXA_M == 1 and ALT >= 200",
              "ref": "FER0029"
            },
            {
              "se": "CAIXA_M == 1",
              "ref": "FER0028"
            },
            {
              "se": "PM >= 540",
              "ref": "FER0006"
            },
            {
              "se": "PM >= 490",
              "ref": "FER0005"
            },
            {
              "se": "PM >= 440",
              "ref": "FER0004"
            },
            {
              "ref": "FER0003"
            }
          ]
        }
      ],
      "minVao": 200,
      "maxW": 1100,
      "desenho": "gaveta",
      "ajuda": "Gaveta recuada atrás da porta, com corrediças Silver",
      "variantes": [
        "2222",
        "2000"
      ],
      "vm": [
        {
          "n": "GAVETA LATERAIS METALICAS+PUXADOR",
          "orla": "2222",
          "cod": "GAVETA_LATERAIS_METALICAS+PUXADOR",
          "set": {
            "caixa": "M"
          },
          "un": [
            "puxador"
          ]
        },
        {
          "n": "GAVETA LATERAIS METALICAS",
          "orla": "2222",
          "cod": "GAVETA_LATERAIS_METALICAS",
          "set": {
            "caixa": "M"
          }
        },
        {
          "n": "GAVETA CAIXA MADEIRA+PUXADOR",
          "orla": "2222",
          "cod": "GAVETA_CAIXA_MADEIRA+PUXADOR",
          "set": {
            "caixa": "N"
          },
          "un": [
            "puxador"
          ]
        },
        {
          "n": "GAVETA CAIXA MADEIRA",
          "orla": "2222",
          "cod": "GAVETA_CAIXA_MADEIRA",
          "set": {
            "caixa": "N"
          }
        },
        {
          "n": "GAVETA DE CORRER+PUXADOR",
          "orla": "2222",
          "cod": "GAVETA_CORRER+PUXADOR",
          "set": {
            "caixa": "C"
          },
          "un": [
            "puxador"
          ]
        },
        {
          "n": "GAVETA DE CORRER",
          "orla": "2222",
          "cod": "GAVETA_CORRER",
          "set": {
            "caixa": "C"
          }
        }
      ]
    },
    "varao": {
      "n": "Varão",
      "cat": "interior",
      "forma": "barra",
      "coloc": "vao",
      "eixos": "xyz",
      "h": 30,
      "medidas": {
        "COMP": "LM"
      },
      "ferragens": [
        {
          "grupo": "varao",
          "n": "Varão (ML)",
          "tipo_mp": "SPP",
          "vs": "varao",
          "qtd": "COMP / 1000"
        },
        {
          "grupo": "suporte_varao",
          "n": "Suportes laterais",
          "tipo_mp": "SUPORTE VARAO",
          "vs": "suporte_varao",
          "qtd": "2"
        },
        {
          "grupo": "suporte_central",
          "n": "Suporte central",
          "tipo_mp": "SUPORTE VARAO",
          "ref": "FER0091",
          "qtd": "1 if COMP > 1200 else 0"
        }
      ],
      "minVao": 700,
      "desenho": "varao",
      "ajuda": "Varão com suportes (central acima de 1200 mm)"
    },
    "led": {
      "n": "Fita LED",
      "cat": "interior",
      "forma": "barra",
      "coloc": "vao",
      "eixos": "xyz",
      "h": 10,
      "medidas": {
        "COMP": "(HM - 20) if ORIENT_V == 1 else (LM - 20)"
      },
      "ferragens": [
        {
          "grupo": "led",
          "n": "Calha LED (ML)",
          "tipo_mp": "ILUMINACAO",
          "vs": "led",
          "qtd": "COMP / 1000"
        },
        {
          "grupo": "cabo_led",
          "n": "Cabo de alimentação",
          "tipo_mp": "ILUMINACAO",
          "ref": "FER0142",
          "qtd": "1"
        },
        {
          "grupo": "transformador",
          "n": "Transformador (1 por artigo)",
          "tipo_mp": "ILUMINACAO",
          "vs": "transformador",
          "qtd": "1",
          "por": "artigo"
        },
        {
          "grupo": "cabo_transf",
          "n": "Cabo do transformador (1 por artigo)",
          "tipo_mp": "ILUMINACAO",
          "ref": "FER0033",
          "qtd": "1",
          "por": "artigo"
        },
        {
          "grupo": "sensor",
          "n": "Sensor de movimento S41 de porta (1 por artigo)",
          "tipo_mp": "ILUMINACAO",
          "ref": "FER0038",
          "qtd": "1",
          "por": "artigo"
        }
      ],
      "minVao": 60,
      "desenho": "led",
      "ajuda": "Calha LED embutida: horizontal (por baixo do teto ou de uma prateleira, ou no fundo) ou vertical numa lateral. Transformador, cabo e sensor: 1 por artigo",
      "params": {
        "orient": {
          "n": "Posição",
          "op": {
            "H": "Horizontal (teto, fundo, prateleira)",
            "V": "Vertical (lateral)"
          },
          "def": "H"
        },
        "lado": {
          "n": "Lateral (se vertical)",
          "op": {
            "E": "Esquerda",
            "D": "Direita",
            "A": "Esq. e dir."
          },
          "def": "E"
        },
        "pos": {
          "n": "Profundidade (frente:trás)",
          "def": "50mm:1",
          "txt": true,
          "ajuda": "Regra do divisor: 1:1 = a meio · 0:1 = encostada à frente · 1:0 = encostada atrás · 75mm:1 = a 75 mm da frente",
          "atalhos": [
            "1:1",
            "50mm:1",
            "0:1",
            "1:0"
          ]
        }
      }
    },
    "sapateira": {
      "n": "Sapateira",
      "cat": "interior",
      "forma": "placa",
      "coloc": "vao",
      "eixos": "xzy",
      "h": 160,
      "medidas": {
        "COMP": "LM - 2",
        "LARG": "PM - 20"
      },
      "material": "corpo",
      "orla": "2000",
      "ferragens": [
        {
          "grupo": "suporte",
          "n": "Suportes",
          "tipo_mp": "SUPORTE PRATELEIRA",
          "vs": "suporte_prateleira",
          "qtd": "4"
        }
      ],
      "minVao": 200,
      "desenho": "sapateira",
      "ajuda": "Prateleira inclinada com batente"
    },
    "cesto": {
      "n": "Cesto extraível",
      "cat": "interior",
      "forma": "acessorio",
      "coloc": "vao",
      "eixos": "xyz",
      "h": 140,
      "medidas": {
        "COMP": "LM - 24",
        "LARG": "PM - 60"
      },
      "ferragens": [
        {
          "grupo": "cesto",
          "n": "Cesto",
          "tipo_mp": "CESTOS",
          "ref": null,
          "qtd": "1"
        }
      ],
      "minVao": 180,
      "desenho": "cesto",
      "ajuda": "Escolha a referência do cesto; sem ela fica «a confirmar»"
    },
    "calceiro": {
      "n": "Porta-calças",
      "cat": "interior",
      "forma": "acessorio",
      "coloc": "vao",
      "eixos": "xyz",
      "h": 110,
      "medidas": {
        "COMP": "LM - 24",
        "LARG": "PM - 60"
      },
      "ferragens": [
        {
          "grupo": "calceiro",
          "n": "Porta-calças extraível",
          "tipo_mp": "ACESSORIOS",
          "ref": null,
          "qtd": "1"
        }
      ],
      "minVao": 150,
      "minW": 450,
      "desenho": "calceiro",
      "ajuda": "Sem referência no Martelo: preço a confirmar"
    },
    "painel": {
      "n": "Painel livre",
      "cat": "livre",
      "forma": "placa",
      "coloc": "painel",
      "params": {
        "orient": {
          "n": "Orientação",
          "op": {
            "V": "Vertical (como lateral)",
            "H": "Horizontal",
            "F": "Frontal"
          },
          "def": "V"
        },
        "dim_c": {
          "n": "Comprimento",
          "def": 600
        },
        "dim_l": {
          "n": "Largura",
          "def": 400
        },
        "x": {
          "n": "X (da esquerda)",
          "def": 0
        },
        "y": {
          "n": "Y (do chão)",
          "def": 0
        },
        "z": {
          "n": "Z (das costas)",
          "def": 0
        }
      },
      "medidas": {
        "COMP": "DIM_C",
        "LARG": "DIM_L"
      },
      "material": "corpo",
      "orla": "2000",
      "desenho": "caixa",
      "ajuda": "Placa com medidas e posição à mão (remates, enchimentos, tampos…)",
      "variantes": [
        "2000",
        "2222",
        "0000",
        "2200",
        "2022"
      ],
      "vm": [
        {
          "n": "Painel[0000]",
          "orla": "0000",
          "cod": "PAINEL_0000"
        },
        {
          "n": "Painel [2000]",
          "orla": "2000",
          "cod": "PAINEL_2000"
        },
        {
          "n": "Painel [2020]",
          "orla": "2020",
          "cod": "PAINEL_2020"
        },
        {
          "n": "Painel [2022]",
          "orla": "2022",
          "cod": "PAINEL_2022"
        },
        {
          "n": "Painel [2200]",
          "orla": "2200",
          "cod": "PAINEL_2200"
        },
        {
          "n": "Painel [2220]",
          "orla": "2220",
          "cod": "PAINEL_2220"
        },
        {
          "n": "Painel [2222]",
          "orla": "2222",
          "cod": "PAINEL_2222"
        },
        {
          "n": "Costa_Acabamento [2222]",
          "orla": "2222",
          "cod": "COSTA_ACABAMENTO_2222"
        },
        {
          "n": "Fundo_Acabamento [2222]",
          "orla": "2222",
          "cod": "FUNDO_ACABAMENTO_2222"
        },
        {
          "n": "Lateral_Acabamento [2222]",
          "orla": "2222",
          "cod": "LATERAL_ACABAMENTO_2222"
        },
        {
          "n": "Painel_Acabamento [2222]",
          "orla": "2222",
          "cod": "PAINEL_ACABAMENTO_2222"
        },
        {
          "n": "Tampo_Acabamento [2222]",
          "orla": "2222",
          "cod": "TAMPO_ACABAMENTO_2222"
        },
        {
          "n": "Prumo [2200]",
          "orla": "2200",
          "cod": "PRUMO_2200"
        },
        {
          "n": "Travessa [2200]",
          "orla": "2200",
          "cod": "TRAVESSA_2200"
        },
        {
          "n": "Travessa [2222]",
          "orla": "2222",
          "cod": "TRAVESSA_2222"
        }
      ]
    },
    "recorte_pilar": {
      "n": "Recorte de pilar",
      "cat": "recorte",
      "forma": "placa",
      "coloc": "recorte_pilar",
      "eixos": "yzx",
      "unico_por": "lado",
      "params": {
        "lado": {
          "n": "Canto de trás",
          "op": {
            "E": "Esquerdo",
            "D": "Direito"
          },
          "def": "E"
        },
        "lx": {
          "n": "Largura do pilar",
          "def": 250
        },
        "pz": {
          "n": "Profundidade do pilar",
          "def": 250
        }
      },
      "medidas": {
        "COMP": "HM",
        "LARG": "PZ - ZI"
      },
      "medidas2": {
        "COMP": "HM",
        "LARG": "LX - ESP_LAT + ESP"
      },
      "material": "corpo",
      "orla": "2000",
      "desenho": "caixa",
      "ajuda": "2 peças em «L» entre o fundo e o teto, a contornar um pilar no canto de trás. As peças que o pilar atravessa aparecem recortadas no 3D"
    },
    "recorte_viga": {
      "n": "Recorte de viga",
      "cat": "recorte",
      "forma": "placa",
      "coloc": "recorte_viga",
      "eixos": "xzy",
      "unico": true,
      "params": {
        "ay": {
          "n": "Altura da viga",
          "def": 250
        },
        "pz": {
          "n": "Profundidade da viga",
          "def": 250
        }
      },
      "medidas": {
        "COMP": "LM",
        "LARG": "PZ - ZI"
      },
      "medidas2": {
        "COMP": "LM",
        "LARG": "AY - ET + ESP"
      },
      "material": "corpo",
      "orla": "2000",
      "desenho": "caixa",
      "ajuda": "2 peças em «L» entre as laterais, a contornar uma viga em cima, atrás. As peças que a viga atravessa aparecem recortadas no 3D"
    }
  },
  "orlas": {
    "descricao": "Código de 4 dígitos [C1 C2 L1 L2] como no Martelo: 0 = sem orla, 1 = orla fina 0,4 mm, 2 = orla grossa 1,0 mm. C1/C2 nos lados do comprimento, L1/L2 nos lados da largura. C1 é o lado da frente (o que se vê), no sentido do comprimento."
  },
  "unioes": {
    "pes": {
      "n": "Pés niveladores",
      "tipo_mp": "PES",
      "vs": "pe",
      "qtd": "4 if COMP <= 1000 else 6",
      "aplica": [
        "fundo",
        "prateleira_fixa",
        "painel"
      ]
    },
    "nivelador_oculto": {
      "n": "Nivelador oculto (conj.)",
      "tipo_mp": "PES",
      "ref": "FER0072",
      "qtd": "1",
      "aplica": [
        "lateral",
        "costas"
      ]
    },
    "pendural": {
      "n": "Pendurais de parede",
      "tipo_mp": "FERRAGENS",
      "ref": null,
      "qtd": "2",
      "aplica": [
        "costas",
        "lateral"
      ]
    },
    "dobradica": {
      "n": "Dobradiças",
      "tipo_mp": "DOBRADICAS",
      "vs": "dobradica",
      "qtd": "2 if COMP <= 900 else 3 if COMP <= 1600 else 4 if COMP <= 2200 else 5",
      "aplica": [
        "painel"
      ]
    },
    "puxador": {
      "n": "Puxador",
      "tipo_mp": "PUXADOR",
      "vs": "puxador",
      "qtd": "1",
      "aplica": [
        "painel",
        "gaveta_int",
        "portas",
        "gavetas_ext"
      ]
    },
    "fechadura": {
      "n": "Fechadura",
      "tipo_mp": "FECHADURAS",
      "ref": "FER0200",
      "qtd": "1",
      "aplica": [
        "portas",
        "gavetas_ext",
        "gaveta_int",
        "painel"
      ]
    },
    "avento": {
      "n": "Avento / compasso",
      "tipo_mp": "FERRAGENS",
      "ref": "FER0022",
      "qtd": "1",
      "aplica": [
        "portas",
        "painel"
      ]
    },
    "suporte": {
      "n": "Suportes de prateleira",
      "tipo_mp": "SUPORTE PRATELEIRA",
      "vs": "suporte_prateleira",
      "qtd": "4",
      "aplica": [
        "painel",
        "prateleira_fixa"
      ]
    },
    "uniao": {
      "n": "Ligadores (união)",
      "tipo_mp": "UNIOES",
      "ref": null,
      "qtd": "4",
      "aplica": [
        "lateral",
        "teto",
        "fundo",
        "divisoria",
        "prateleira_fixa",
        "painel",
        "divisao_p"
      ]
    },
    "sensor_s41": {
      "n": "Sensor de movimento S41 (porta)",
      "tipo_mp": "ILUMINACAO",
      "ref": "FER0038",
      "qtd": "1",
      "aplica": [
        "led",
        "portas",
        "teto",
        "prateleira_fixa"
      ]
    }
  },
  "operacoes_regra": {
    "porta_correr": {"d": "MONTAGEM PORTA CORRER", "maq": "MANUAL", "min": 30},
    "gaveteiro": {
      "d": "MONTAGEM GAVETEIRO",
      "maq": "MANUAL",
      "min": 60
    },
    "gaveta": {
      "d": "MONTAGEM GAVETA",
      "maq": "MANUAL",
      "min": 30
    }
  },
  "diversas": {
    "ref": "FER0106",
    "cent": 10
  }
};
