# Repor o Martelo num PC novo

Para o dia em que o disco do PC onde vive o Martelo avarie. Tudo o que é preciso está em
`\\SERVER_LE\Backup\Backup_Martelo_V3` (e o código também no GitHub).

## O que está na pasta

| Onde | O que é |
|---|---|
| `martelo_v3_<data>.sql.gz` | A base dos orçamentos e da produção (a mais importante) |
| `martelo_catalogos_<data>.sql.gz` | Os catálogos dos fornecedores |
| `orcamentos_v2_<data>.sql.gz` | A base do Martelo V2 (consulta) |
| `Codigo\martelo_codigo_<data>.bundle` | O código todo, com o histórico |
| `Codigo\martelo_por_gravar_<data>.zip` | Alterações ao código que ainda não estavam gravadas no git |
| `Ficheiros\martelo_ficheiros_<data>.zip` | Listas de material das obras, imagens, modelos Excel, listas do iMos, notas e regras do Claude, e o `.env` (passwords) |
| `Ficheiros\imos_ferragens_<data>.zip` | A pasta `CONFIGURACAO_FERRAGENS_IMOX_IX` |
| `Memoria_Claude\memoria_claude_<data>.zip` | A memória do Claude |
| `Instalador\Setup_Martelo_V3_<versão>.exe` | O instalador da última versão |
| `ultima_copia.txt` | Quando foi a última cópia e se correu bem |

Guardam-se os últimos 14 dias. Do instalador fica só a última versão.

**Passwords:** as do ficheiro `.env` vão no `martelo_ficheiros_<data>.zip`, dentro de `Projeto`. A do root do
MySQL não está em lado nenhum: guardá-la à parte. Num PC novo, o MySQL pede uma nova ao instalar.

## Passo a passo

1. **Dar ao PC novo o mesmo endereço de rede do antigo** (`192.168.5.201`). Os PCs dos colegas procuram a
   base nesse endereço.
2. **Instalar** o MySQL Server 8.0 com o Workbench, o Python 3.12, o Git e o 7-Zip.
3. **Repor as bases.** Copiar os três `.sql.gz` mais recentes para o PC e descomprimir com o 7-Zip. No
   Workbench, com a conta root, criar as bases vazias:

   ```sql
   CREATE DATABASE martelo_v3 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE DATABASE martelo_catalogos CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE DATABASE orcamentos_v2 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

   Depois **Server › Data Import › Import from Self-Contained File**, um ficheiro de cada vez, escolhendo
   a base certa em «Default Target Schema».
4. **Repor o código**, numa janela do PowerShell em `Documents`:

   ```powershell
   git clone -b main "\\SERVER_LE\Backup\Backup_Martelo_V3\Codigo\martelo_codigo_<data>.bundle" Martelo_Orcamentos_V3
   ```

   Para voltar a ligar ao GitHub, dentro da pasta:
   `git remote set-url origin https://github.com/PauloCatarino/Martelo_Orcamentos_V3.git`
5. **Preparar o Python**, dentro da pasta do projeto: `python -m venv .venv` e depois
   `.venv\Scripts\python.exe -m pip install -r requirements.txt`.
6. **Repor o `.env`:** tirá-lo de `Projeto` no `martelo_ficheiros_<data>.zip` para a pasta do projeto. O
   `deploy\.env.producao`, do mesmo zip, volta para `deploy` (é preciso para gerar instaladores).
7. **Contas do MySQL.** Os acessos de cada pessoa não vêm na cópia da base. Criam-se outra vez com
   `deploy\LEIA-ME_contas_mysql.md`, `deploy\mysql_catalogos.sql` e `deploy\mysql_conta_copias.sql`.
   Usar para cada conta a password que está no `.env`.
8. **Ficheiros.** Abrir o `martelo_ficheiros_<data>.zip` e repor o que fizer falta. A memória do Claude vai
   para `C:\Users\<utilizador>\.claude\projects\<projeto>\memory`.
9. **Voltar a ligar as cópias:** `scripts\instalar_backup_agendado.ps1`, numa janela de administrador.
10. **Confirmar:** abrir o Martelo, procurar um orçamento recente e pedir a um colega que entre.

Os colegas não precisam de reinstalar nada. Se for preciso, o instalador está na subpasta `Instalador`.
