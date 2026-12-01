"""Vocabulário leve para fatos pessoais, identidade e intenção conversacional."""
import re
import unicodedata
from dataclasses import dataclass


def normalizar(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto.casefold())
                   if unicodedata.category(c) != "Mn")


def palavras(texto: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", normalizar(texto)))


@dataclass(frozen=True)
class Fato:
    assunto: str
    valor: str
    frase: str
    categoria: str

    @property
    def chave(self) -> str:
        return f"{self.assunto}:{valor_canonico(self.assunto, self.valor)}"


def valor_canonico(assunto: str, valor: str) -> str:
    valor = palavras(valor)
    if assunto == "estudo":
        return re.sub(r"^ti(?= |$)", "tecnologia da informacao", valor)
    if assunto == "hobby":
        return re.sub(r" (?:nos fins de semana|aos fins de semana|no meu tempo livre|nas horas vagas)$", "", valor)
    return valor


# Assuntos de valor único. Cursos, veículos, preferências gerais e hobbies podem coexistir.
UNICO = {"nome", "cidade", "profissao", "empregador", "idioma_resposta"}
PADROES = (
    ("nome", r"(?:meu nome e|me chamo|se chama|pode me chamar de|chamo-me|sou o|sou a)",
     "se chama", "pessoal"),
    ("cidade", r"(?:moro|mora|resido|reside|vivo|vive)\s+(?:na cidade de|em)|"
     r"(?:me mudei|se mudou|mudei)(?: de .+?)? para", "mora em", "pessoal"),
    ("profissao", r"(?:trabalho|trabalha|atuo|atua|estou trabalhando) como|minha profissao e",
     "trabalha como", "trabalho"),
    ("empregador", r"(?:trabalho|trabalha|atuo|atua) (?:na|no|para a|para o|em)|"
     r"(?:fui contratado|fui contratada) pel[ao]", "trabalha em", "trabalho"),
    ("estudo", r"(?:estudo|estuda|curso|cursei|faco (?:um )?curso de|estou estudando|"
     r"estou fazendo (?:um )?curso de|esta estudando|aprendo|estou aprendendo)",
     "estuda", "estudos"),
    ("veiculo", r"(?:meu (?:carro|veiculo|automovel) e|(?:tenho|possuo|comprei|possui) "
     r"(?:um |uma )?|(?:meu novo (?:carro|veiculo) e))", "possui", "pessoal"),
    ("idioma_resposta", r"(?:prefiro|prefere|quero) (?:receber )?respostas em",
     "prefere respostas em", "preferencias"),
    ("alergia", r"(?:tenho|tem) alergia a", "tem alergia a", "pessoal"),
    ("pet", r"(?:adotei|adotou|tenho|tem) (?:uma? )?((?:gata?|gato|cachorr[oa]|cao) "
     r"(?:chamad[oa]|de nome) .+)", "tem", "pessoal"),
    ("hobby", r"(?:gosto|gosta|adoro|adora) de (?:tocar|praticar)|(?:toco|toca|pratico|pratica)",
     "pratica", "preferencias"),
    ("consumo", r"(?:tomo|toma|consumo|consome|bebo|bebe)", "consome", "preferencias"),
    ("preferencia", r"(?:prefiro|prefere|gosto (?:muito )?de|gosta (?:muito )?de|adoro|adora)",
     "prefere", "preferencias"),
)
INTRO = r"(?:(?:o usuario|a usuaria|eu|atualmente|agora|na verdade|ja te falei que)\s+)*"
VEICULO = r"(?:carro|veiculo|automovel|moto|motocicleta)"


def interpretar(texto: str) -> Fato | None:
    texto = unicodedata.normalize("NFC", texto).strip(" \t.;!,:\"")
    plano = normalizar(texto)
    for assunto, padrao, verbo, categoria in PADROES:
        if assunto == "pet":
            match = re.fullmatch(INTRO + padrao, plano)
        else:
            match = re.fullmatch(INTRO + rf"(?:{padrao})\s*(.+)", plano)
        if not match:
            continue
        valor = texto[match.start(1):].strip()
        if assunto == "veiculo":
            # Uma posse sem tipo explícito precisa de indicação de modelo/ano ou tipo.
            modelo_ano = re.fullmatch(r"[\w-]+(?: [\w-]+){0,3} (?:19|20)\d{2}", valor)
            if not (re.search(rf"^(?:meu |(?:tenho|possuo|possui|comprei) (?:um |uma )?){VEICULO}\b",
                              re.sub(INTRO, "", plano, count=1)) or modelo_ano
                    or re.match(rf"(?:um |uma )?{VEICULO}\b", normalizar(valor))):
                continue
            valor = re.sub(r"^(?:um|uma)\s+", "", valor, flags=re.I)
            valor = re.sub(rf"^{VEICULO}\s+(?:da marca |modelo )?", "", valor, flags=re.I)
        if assunto == "nome" and (len(valor.split()) > 5 or (
            re.search(r"\bsou [ao] ", plano[:20]) and not valor[0].isupper()
        )):
            continue
        if len(valor) <= 240 and palavras(valor):
            return Fato(assunto, valor, f"O usuário {verbo} {valor}.", categoria)
    return None


def identidade(conteudo: str) -> str:
    fato = interpretar(conteudo)
    return fato.chave if fato else f"texto:{palavras(conteudo) or conteudo.casefold()}"


def declaracoes(mensagem: str) -> list[str]:
    insegura = r"\b(se eu|talvez|hipoteticamente|exemplo|imagine|suponha|finja|hoje|ontem|amanha)\b"
    divisao = r"[,;]+\s*|\s+e\s+(?=(?:agora |eu )?(?:moro|estudo|trabalho|tenho|"
    divisao += r"prefiro|comprei|possuo|gosto|fa[cç]o|toco|sou|me chamo)\b)"
    frases = re.findall(r"[^.!?\n]+[.!?]*", mensagem)
    return [subparte for frase in frases if "?" not in frase and not re.search(insegura, normalizar(frase))
            for p in re.split(divisao, frase, flags=re.I) if p.strip()
            for subparte in separar_habitos(p.strip(" .!"))]


def separar_habitos(texto: str) -> list[str]:
    marca = re.match(r"^(nos fins de semana|aos fins de semana|no meu tempo livre|nas horas vagas)\s+",
                     normalizar(texto))
    if not marca:
        return separar_atividades(texto)
    return [f"{p} {texto[:marca.end(1)].lower()}" for p in separar_atividades(texto[marca.end():])]


def separar_atividades(texto: str) -> list[str]:
    partes = re.split(r"\s+e\s+(?=(?:correr|tocar|praticar|caminhar|nadar|pedalar)\b)",
                      texto, flags=re.I)
    prefixo = re.match(r"^(?:(?:o usu.rio|a usu.ria|eu) )?(?:gosto|gosta|adoro|adora) de ",
                       partes[0], flags=re.I)
    if not prefixo or len(partes) == 1:
        return [texto]
    return [partes[0], *(prefixo[0] + parte for parte in partes[1:])]


ASSUNTOS = {
    "nome": r"\bnome\b|\bme chamo\b",
    "cidade": r"\b(?:moro|morar|moradia|resido|residencia|cidade|endereco)\b",
    "veiculo": rf"\b{VEICULO}s?\b",
    "profissao": r"\b(?:profissao|cargo|trabalho|emprego)\b",
    "empregador": r"\b(?:empresa|empregador|emprego|onde trabalho)\b",
    "estudo": r"\b(?:estudo|estudos|estudar|curso|idioma)\b",
    "idioma_resposta": r"\b(?:idioma|lingua)\s+(?:das |de )?respostas\b|\brespostas em\b",
    "preferencia": r"\b(?:preferencias?|gosto|gostar|favorit[oa]s?)\b",
    "alergia": r"\balergi[ac]\w*\b",
    "pet": r"\b(?:gata?|gato|cachorr[oa]|cao|pet|animal)\b",
    "hobby": r"\b(?:instrumento|hobby|passatempo|toco|tocar|pratico)\b",
}


def assuntos(texto: str) -> set[str]:
    plano = normalizar(texto)
    return {nome for nome, padrao in ASSUNTOS.items() if re.search(padrao, plano)}


ESQUECER = re.compile(
    r"^(?:por favor[ ,]+)?(?:voce |pode |quero que voce )?(?:"
    r"esqueca|esquecer|apague|apagar|remova|remover|exclua|excluir|"
    r"nao lembre(?: mais)?|nao quero que (?:voce )?lembre(?: mais)?)\b[ ,:]*"
)


def pedido_esquecimento(mensagem: str) -> str | None:
    return ESQUECER.sub("", normalizar(mensagem), count=1).strip(" .!?;") if ESQUECER.match(
        normalizar(mensagem)
    ) else None
