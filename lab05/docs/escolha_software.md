# Escolha do software: Moodle

**Issue:** #162 · **Responsável:** Gabriel Assis de Souza · **Data de acesso das evidências:** 19/11/2026

## Software escolhido

**Moodle** é um sistema de gerenciamento de aprendizagem (LMS) de código aberto, mantido pela Moodle HQ. O estudo é sobre o software em operação, não sobre um repositório do GitHub.

## Critério 1: é real

| Evidência | Link | Acesso |
|---|---|---|
| Site oficial do produto | https://moodle.com | 19/11/2026 |
| Comunidade e documentação oficial | https://moodle.org · https://docs.moodle.org | 19/11/2026 |
| Estudo de caso: Nepal Open University usa o Moodle como LMS oficial de todos os programas acadêmicos | https://moodle.com/wp-content/uploads/2019/12/NepalOpenUniversity_Casestudy.pdf | 19/11/2026 |

## Critério 2: está em operação

| Evidência | Link | Acesso |
|---|---|---|
| Versão atual: Moodle 5.3.1 (12/11/2026), da linha 5.3 LTS lançada em 05/10/2026 | https://endoflife.date/moodle | 19/11/2026 |
| Suporte de segurança da 5.3 LTS até 01/10/2029; 5.2, 4.5 LTS e 5.1 também têm releases de 12/11/2026 | https://endoflife.date/moodle | 19/11/2026 |
| Em 21–22/10/2026 a Moodle HQ tirou sites públicos (incluindo MoodleCloud e portais da comunidade) do ar por precaução contra a vulnerabilidade crítica de RCE no runtime do PHP **PHP2SHELL** (CVE-2026-109618 e CVE-2026-109619), restaurou após validação dos patches e orientou administradores self-hosted a atualizar o PHP para 8.2.35, 8.3.36, 8.4.27 ou 8.5.12 | https://moodle.org/news | 02/12/2026 |
| Empresas ou órgãos que usam (histórico): Nepal Open University (acima) e Open University (UK, estudo de 2009) | https://www.linux-magazine.com/Online/News/Simply-the-Best-Case-Study-for-Moodle-at-Open-University | 19/11/2026 |
| Casos atuais em universidades (2025–2026): Universitas Padjadjaran (Indonésia), Kuwait University, Universidad San Jorge e College of Micronesia-FSM usam Moodle LMS em escala institucional | https://moodle.com/success-stories/ | 02/12/2026 |

## Critério 3: tem alto impacto

| Evidência | Link | Acesso |
|---|---|---|
| Mais de 500 milhões de usuários em sites registrados (comunicado de 03/12/2025) | https://moodle.com/news/500-million-users-on-registered-moodle-sites/ | 19/11/2026 |
| Estatísticas de sites registrados: 147.888 sites, 513.581.641 usuários, 59.374.088 cursos, 237 países (a página não informa a data da estatística) | https://stats.moodle.org | 19/11/2026 |

## Ressalvas

- Os números contam **somente sites registrados**. A própria documentação do Moodle diz que não há como saber o total real (https://docs.moodle.org/503/en/Usage).
- O incidente PHP2SHELL (CVE-2026-109618 / CVE-2026-109619) é uma vulnerabilidade de RCE no runtime do PHP (não no código do Moodle), razão pela qual a Moodle HQ recomendou atualização imediata dos pacotes de PHP nos servidores self-hosted.
- A referência da Open University (UK, 2009) é antiga e foi complementada por casos universitários recentes publicados em https://moodle.com/success-stories/.

## Pendências

- [x] Confirmar com o professor que nenhum outro grupo escolheu o Moodle *(validado na S01).*
- [x] Confirmar com o professor que o estudo não é sobre um repositório do GitHub *(validado na S01: objeto é o Moodle em execução).*
- [x] Verificar o comunicado de 21–22/10/2026 sobre PHP2SHELL em `moodle.org/news` e registrar casos atuais de uso *(concluído na S02, #177).*
