"""Banco de palavras por categoria (pt-BR) — agora com DICA por palavra.

Curadoria: cada palavra tem uma dica que aponta para o *domínio* da palavra
(contexto, uso, aparência) sem ser sinônimo. Uma boa dica deixa o impostor
blefar de forma plausível, mas ainda passível de escorregar. Dica sinônima
deixa o impostor forte demais; dica genérica demais é inútil.

Estrutura: dict[categoria, dict[palavra, dica]]. `palavras_de` continua
devolvendo list[str] (compatível com sortear_palavra e a dedup por histórico);
`dica_de` é o lookup novo, usado só para o impostor.
"""
from __future__ import annotations

BANCO: dict[str, dict[str, str]] = {
    "comidas": {
        "feijoada": "prato pesado, de panela, típico do almoço de fim de semana",
        "açaí": "algo gelado e roxo que virou febre nas academias",
        "pizza": "comida redonda que se divide em fatias e chega de moto",
        "tapioca": "quitute branco e enrolado, lanche rápido do Nordeste",
        "brigadeiro": "docinho escuro presente em toda festa de aniversário",
        "coxinha": "salgado frito com formato pontudo",
        "pão de queijo": "quitute mineiro quentinho da padaria",
        "moqueca": "prato de peixe cozido no dendê",
        "vatapá": "creme temperado e cremoso típico da Bahia",
        "pastel": "salgado frito e chapado, clássico de feira",
    },
    "filmes": {
        "cidade de deus": "filme brasileiro sobre violência numa favela do Rio",
        "tropa de elite": "filme brasileiro sobre polícia e tráfico no Rio",
        "auto da compadecida": "comédia nordestina com dois amigos espertos",
        "central do brasil": "drama de uma mulher e um menino cruzando o país",
        "bacurau": "suspense num vilarejo isolado do sertão",
        "aquarius": "drama de uma mulher que se recusa a deixar o prédio",
        "que horas ela volta": "drama sobre uma empregada doméstica e a patroa",
    },
    "profissoes": {
        "dentista": "profissional que cuida da sua boca",
        "programador": "passa o dia escrevendo código na frente da tela",
        "eletricista": "chamado quando falta luz ou dá um curto",
        "professor": "passa o dia ensinando numa sala",
        "enfermeiro": "cuida de pacientes no hospital, mas não é o médico",
        "arquiteto": "projeta como as construções vão ficar",
        "cozinheiro": "manda na comida de um restaurante",
        "piloto": "responsável por conduzir uma aeronave",
        "veterinário": "médico que atende animais",
    },
    "lugares": {
        "praia": "lugar de areia onde se vai no calor",
        "aeroporto": "onde se embarca para viajar para longe",
        "hospital": "lugar de jaleco branco e emergência",
        "shopping": "lugar fechado cheio de lojas e praça de alimentação",
        "biblioteca": "lugar silencioso cheio de livros",
        "estádio": "onde a torcida grita durante os jogos",
        "floresta": "lugar cheio de árvores e bichos",
        "mercado": "onde se faz as compras da semana",
        "academia": "lugar de suor, peso e esteira",
        "cinema": "lugar escuro de tela grande e pipoca",
    },
    "animais": {
        "capivara": "o maior roedor do mundo, comum perto de rios",
        "onça": "felino grande e pintado das matas brasileiras",
        "tucano": "ave de bico grande e colorido",
        "boto": "animal aquático presente em lendas amazônicas",
        "arara": "ave grande e muito colorida",
        "preguiça": "bicho lento que vive pendurado em árvores",
        "tamanduá": "come formigas com a língua comprida",
        "jacaré": "réptil de água com muitos dentes",
        "golfinho": "mamífero marinho brincalhão e inteligente",
        "coruja": "ave noturna de olhos grandes",
    },
}

CATEGORIAS = list(BANCO.keys())

# índice palavra -> dica (para lookup O(1) na hora de montar o papel do impostor)
_DICAS: dict[str, str] = {
    palavra: dica for cat in BANCO.values() for palavra, dica in cat.items()
}


def palavras_de(categoria: str | None) -> list[str]:
    """Só as palavras (compatível com o resto do domínio). Sem categoria, junta tudo."""
    if categoria is None:
        return [p for cat in BANCO.values() for p in cat.keys()]
    return list(BANCO.get(categoria, {}).keys())


def dica_de(palavra: str) -> str | None:
    """Dica da palavra sorteada — enviada apenas ao impostor."""
    return _DICAS.get(palavra)