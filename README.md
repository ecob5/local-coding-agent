# Local Coding Agent

Um agente de programação para terminal, construído em Python. Ele conversa com um modelo compatível com a API da OpenAI e usa ferramentas para ler e escrever arquivos ou executar comandos no projeto.

## Requisitos

- Python 3.14+
- Uma chave da API do OpenRouter

Defina a chave no ambiente:

```sh
export OPENROUTER_API_KEY="sua-chave"
```

No Windows PowerShell:

```powershell
$env:OPENROUTER_API_KEY = "sua-chave"
```

## Uso

```sh
./your_program.sh -p "Leia o README e descreva o projeto."
```

O agente repete a conversa enquanto o modelo precisar de uma ferramenta. Os arquivos lidos e escritos ficam limitados ao diretório do projeto. Os comandos do Bash são executados a partir desse mesmo diretório.
