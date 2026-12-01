$ErrorActionPreference = 'Stop'

function Registrar($Etapa, $Valor) {
    [ordered]@{
        timestamp = [DateTimeOffset]::UtcNow.ToString('o')
        etapa = $Etapa
        resultado = $Valor
    } | ConvertTo-Json -Depth 8 -Compress
}

function Verificar($Condicao, $Mensagem) {
    if (-not $Condicao) { throw $Mensagem }
}

$api = 'http://127.0.0.1:8000'
$joao = @{ 'X-API-Key' = 'dev-key-joao' }
$maria = @{ 'X-API-Key' = 'dev-key-maria' }
$texto = 'Meu codinome de teste e FarolVioleta.'
$novoTexto = 'Meu codinome de teste e FarolDourado.'

Registrar 'api_health' (Invoke-RestMethod "$api/health")
Registrar 'frontend_health' (Invoke-RestMethod 'http://127.0.0.1:8501/_stcore/health')
docker compose exec -T frontend python -c "import requests; r=requests.get('http://api:8000/health', timeout=5); r.raise_for_status()"
Verificar ($LASTEXITCODE -eq 0) 'Frontend sem comunicacao com a API.'
Registrar 'frontend_api' 'ok'
$modelos = docker compose exec -T ollama ollama list
Verificar ($LASTEXITCODE -eq 0 -and ($modelos -match 'llama3\.2')) 'Modelo ausente.'
Registrar 'modelo' $modelos

$corpo = @{content = $texto; category = 'evidencia'} | ConvertTo-Json -Compress
$memoria = Invoke-RestMethod "$api/memories" -Method Post -Headers $joao -ContentType 'application/json' -Body $corpo
$item = "$api/memories/$($memoria.id)"
try {
    Verificar ($memoria.content -eq $texto) 'Falha ao criar memoria.'
    Registrar 'adicao' $memoria
    $consulta = Invoke-RestMethod $item -Headers $joao
    Verificar ($consulta.content -eq $texto) 'Falha ao consultar memoria.'
    Registrar 'consulta' $consulta
    $isolamento = curl.exe --silent --output NUL --write-out '%{http_code}' -H 'X-API-Key: dev-key-maria' $item
    Verificar ($isolamento -eq '404') 'A outra conta consegue consultar o item.'
    Registrar 'isolamento' $isolamento

    $corpo = @{content = $novoTexto; category = 'evidencia'} | ConvertTo-Json -Compress
    $atualizada = Invoke-RestMethod $item -Method Put -Headers $joao -ContentType 'application/json' -Body $corpo
    Verificar ($atualizada.content -eq $novoTexto) 'Falha ao atualizar a memoria.'
    Registrar 'atualizacao' $atualizada
    docker compose restart api | Out-Host
    Verificar ($LASTEXITCODE -eq 0) 'Falha ao reiniciar a API.'
    docker compose up -d --wait --wait-timeout 120 | Out-Host
    Verificar ($LASTEXITCODE -eq 0) 'Os servicos nao voltaram apos o reinicio.'
    $persistida = Invoke-RestMethod $item -Headers $joao
    Verificar ($persistida.content -eq $novoTexto) 'A memoria atualizada se perdeu apos reiniciar.'
    Registrar 'persistencia' $persistida

    $corpo = @{message = 'Qual e o meu codinome de teste? Responda em uma frase.'} | ConvertTo-Json -Compress
    $respostaHttp = Invoke-WebRequest "$api/chat" -UseBasicParsing -Method Post -Headers $joao -ContentType 'application/json' -Body $corpo -TimeoutSec 185
    $resposta = [Text.Encoding]::UTF8.GetString($respostaHttp.RawContentStream.ToArray()) | ConvertFrom-Json
    Registrar 'chat' $resposta
    Verificar ($resposta.reply -match 'FarolDourado') 'O chat nao recuperou o codinome atualizado.'
} finally {
    Invoke-RestMethod $item -Method Delete -Headers $joao | Out-Null
    $ausencia = curl.exe --silent --output NUL --write-out '%{http_code}' -H 'X-API-Key: dev-key-joao' $item
    Verificar ($ausencia -eq '404') 'O item excluido ainda pode ser consultado.'
    Registrar 'exclusao' $ausencia
}
