# Natal Garage — Sistema Local de Gestão de Oficina, Prontuário e Garantias (v1.7)

Sistema web leve e offline-first desenvolvido para gerenciar ordens de serviço, histórico de manutenção por veículo/placa, controle financeiro e emissão de comprovantes para WhatsApp em uma oficina mecânica automotiva.

## Contexto e Motivação
Este projeto nasceu de uma demanda real: estruturar o controle operacional de uma oficina mecânica familiar que operava sem registro digital centralizado. 

* *Caráter do projeto:* Desenvolvido voluntariamente (sem fins lucrativos) durante períodos de folga do trabalho principal.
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