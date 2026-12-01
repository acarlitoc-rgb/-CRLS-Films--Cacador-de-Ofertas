import os, re, json, base64
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
import anthropic

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
MODEL = os.environ.get("MODEL", "claude-sonnet-5-5")

@app.get("/")
def ok():
    return {"status": "CRLS Films - Cacador de Ofertas"}

@app.post("/buscar")
async def buscar(texto: str = Form(""), regras: str = Form(""), foto: UploadFile = File(None)):
    content = []
    if foto is not None:
        img = await foto.read()
        if img:
            content.append({"type": "image", "source": {"type": "base64",
                "media_type": foto.content_type or "image/jpeg",
                "data": base64.b64encode(img).decode()}})
    prompt = (
        "Voce ajuda um brasileiro a comprar online. "
        + ("Identifique o produto da foto. " if content else "")
        + (f"Produto informado: {texto}. " if texto else "")
        + f"Regras do usuario: {regras}. "
        "Pesquise na web (Mercado Livre, Amazon Brasil, Magalu, Shopee, Kabum etc.) anuncios reais "
        "deste produto no Brasil e compare preco, nota e numero de avaliacoes. "
        "Escolha os 4 melhores seguindo as regras, do melhor para o pior. "
        "Nao invente precos nem links: use so o que achou; se nao souber, deixe null. "
        "Responda SOMENTE JSON: {\"produto\":\"nome\",\"melhor\":\"1 frase dizendo por que o primeiro ganhou\","
        "\"resultados\":[{\"loja\":\"\",\"titulo\":\"\",\"preco\":\"R$ ...\",\"nota\":\"4,7\","
        "\"avaliacoes\":\"1200\",\"link\":\"https://...\"}],\"alerta\":\"1 cuidado contra golpe\"}"
    )
    content.append({"type": "text", "text": prompt})
    try:
        r = client.messages.create(
            model=MODEL, max_tokens=2500,
            tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 6}],
            messages=[{"role": "user", "content": content}],
        )
        txt = "".join(b.text for b in r.content if b.type == "text")
        m = re.search(r"\{.*\}", txt, re.S)
        return json.loads(m.group(0))
    except Exception as e:
        return {"erro": "Nao consegui buscar agora. Tente de novo.", "detalhe": str(e)[:200]}
