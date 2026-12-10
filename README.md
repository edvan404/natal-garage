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
