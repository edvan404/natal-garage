# Natal Garage — Sistema Local de Gestão de Oficina, Prontuário e Garantias (v1.7)

Sistema web leve e offline-first desenvolvido para gerenciar ordens de serviço, histórico de manutenção por veículo/placa, controle financeiro e emissão de comprovantes para WhatsApp em uma oficina mecânica automotiva.

## Contexto e Motivação
Este projeto nasceu de uma demanda real: estruturar o controle operacional de uma pequena oficina mecânica que operava sem registro digital centralizado. 

* *Caráter do projeto:* Desenvolvido voluntariamente (sem fins lucrativos).
* *Objetivo técnico:* Aplicar conceitos de arquitetura de sistemas locais, redes TCP/IP, automação em Windows e persistência de dados para resolver um gargalo operacional real, eliminando a dependência de conexão externa com a internet ou mensalidades de nuvem.

---

## Arquitetura da Solução

O sistema opera em modelo cliente-servidor dentro da rede local (LAN), permitindo que o mecânico lance ordens de serviço diretamente pelo navegador do celular enquanto o computador da oficina centraliza o armazenamento.

```text
[ Navegador Celular / PC ] 
           │  HTTP (Porta TCP 8080 - Rede Wi-Fi Privada)
           ▼
[ Servidor Python (server.py - 0.0.0.0:8080) ]
           │  Leitura / Gravação Local
           ▼
[ Persistência JSON (natal_garage_db.json) + Backups Datados ]
```

## Principais Funcionalidades

* *Prontuário de Frota e Clientes:* Busca rápida por nome, modelo do veículo, placa, número da OS ou peça substituída.
* *Gestão de Ordens de Serviço:* Cadastro de serviços e peças, controle de status de pagamento, saldo a receber e histórico de garantias.
* *Comunicação Rápida:* Geração de resumo formatado para envio direto via WhatsApp e versão para impressão.
* *Resiliência Offline:* Funciona integralmente na rede Wi-Fi local, com exportação de backups em formato .json.

---

## Implantação e Infraestrutura (Windows 11)

O ambiente de produção foi estruturado em um notebook Windows 11 para operar de forma contínua e silenciosa:

1. *Runtime e Escuta de Rede:* Executado via Python 3.12 com bind em 0.0.0.0:8080 para aceitar conexões dos dispositivos da sub-rede local.
2. *Endurecimento de Firewall (Hardening):* Regra de entrada configurada via netsh restringindo o tráfego TCP na porta 8080 exclusivamente ao perfil de rede *Privada* e à faixa *LocalSubnet*, bloqueando acessos externos ou em redes públicas.
3. *Automação em Segundo Plano:* Scripts .bat integrados ao PowerShell (-WindowStyle Hidden) para iniciar e encerrar o servidor sem manter janelas de terminal abertas, combinados com ajuste de plano de energia para manter a operação ativa mesmo com a tampa do notebook fechada.

---

## Como Executar Localmente

1. Certifique-se de ter o *Python 3.10+* instalado no Windows.
2. Clone este repositório e renomeie db_exemplo.json para natal_garage_db.json.
3. Execute Iniciar_Natal_Garage.bat (ou rode python server.py no terminal).
4. Acesse no navegador local: [http://127.0.0.1:8080](http://127.0.0.1:8080) (ou http://<IP-LOCAL-DO-PC>:8080 pelo celular na mesma rede Wi-Fi).

---

## Transparência e Autoria

* *Concepção, Arquitetura e Infraestrutura:* Edvan Carvalho de Oliveira (levantamento de requisitos junto à oficina, definição de fluxo operacional, modelagem do banco local, configuração de rede/firewall, automação em Windows e homologação em produção).
* *Implementação de Código:* Desenvolvido com apoio de Inteligência Artificial como copiloto de programação para geração da interface web e do servidor HTTP em Python.




# Natal Garage — Sistema Local de Gestão para Oficina Mecânica (v1.7.1)

Sistema web leve e *local-first* para gestão operacional de oficina mecânica: abertura de Ordem de Serviço (OS), histórico por placa/veículo, controle de quilometragem, vistoria, garantias, status financeiro e emissão de comprovantes para balcão e celular.

> **Nota de desenvolvimento:** Concepção, arquitetura de dados, requisitos operacionais e infraestrutura local projetados por **Edvan Carvalho de Oliveira**, com implementação de código acelerada por Inteligência Artificial (copiloto).

---

## Arquitetura e Segurança (v1.7.1)

* **Zero dependências externas no back-end:** Servidor HTTP multithread escrito 100% com a biblioteca padrão do Python 3 (`server.py`).
* **Blindagem de arquivos estáticos (*Allowlist*):** O servidor entrega exclusivamente a interface HTML autorizada, bloqueando com `HTTP 403` qualquer tentativa de acesso direto via rede a `natal_garage_db.json`, `backups/`, `server.py` ou arquivos de log.
* **Persistência atômica e backups:** Gravação em arquivo temporário com substituição atômica (`os.replace`), controle de concorrência por `threading.Lock`, validação básica de payload (limite de 15 MB) e backup diário automático em `./backups/` (retenção dos últimos 30 dias).
* **Contingência local:** O front-end mantém espelhamento em `IndexedDB` no navegador para consulta e operação caso o servidor local esteja temporariamente indisponível.

---

## Como Executar (Windows)

1. Instale o **Python 3.10+** e clone ou extraia este repositório em um diretório local sem caracteres especiais (ex.: `C:\Natal Garage`).
2. *(Opcional)* Para iniciar com uma base de exemplo vazia/fictícia, copie `db_exemplo.json` como `natal_garage_db.json`. Caso contrário, o servidor criará um banco limpo automaticamente no primeiro arranque.
3. Dê dois cliques em **`Iniciar_Natal_Garage.vbs`** para subir o servidor em segundo plano (sem janela de terminal) na porta `8080`.
4. Acesse no navegador do computador: `http://127.0.0.1:8080` (ou pelo IP local do computador na rede Wi-Fi para acesso via celular).
5. Para encerrar o serviço com segurança, dê dois cliques em **`Parar_Natal_Garage.vbs`**.

> **Inicialização automática:** Para iniciar o servidor junto com o Windows, crie um atalho de `Iniciar_Natal_Garage.vbs` e mova-o para a pasta aberta pelo comando `shell:startup` (`Win + R`).

---

## Modelo de Dados e Fontes de Verdade

* **`natal_garage_db.json` (Produção):** Arquivo único de verdade utilizado pelo servidor local em operação (ignorado pelo Git).
* **`db_exemplo.json` (Teste/Desenvolvimento):** Exemplo sanitizado seguindo o contrato atual (`app`, `version`, `updatedAt`, `clientMeta`, `records`).
* **Registros de demonstração (*seed*):** O catálogo embutido no HTML é utilizado apenas como visualização demonstrativa quando o sistema é aberto sem servidor e sem dados locais prévios.

---

## Roadmap Técnico (Próximas Evoluções)

* **v1.8 (Resiliência Offline e Autenticação):** Implementação de fila de pendências (*outbox*) com merge por `id` e `updatedAt` para sincronização offline bidirecional e token de sessão local configurado fora do repositório.
* **v2.0 (Modularização e Offline Completo):** Separação do bundle HTML em módulos (`app.js`, `storage.js`, `styles.css`), empacotamento local das bibliotecas de exportação (PDF/XLSX) e testes automatizados de persistência.

