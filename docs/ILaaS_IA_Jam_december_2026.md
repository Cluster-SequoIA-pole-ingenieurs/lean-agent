# Retour d'expérience IA Jam 7-8 décembre 2026 - ILaaS x GENCI 

Nom : SAGE

Prénom : Clément

Mail : clement.sage@irisa.fr

***

# Description du cas d'usage

## Sujet scientifique

Au sein de l'UBS/IRISA, avec Nicolas Courty, nous avons développé un premier POC d'agent pour la preuve formelle en Lean / Mathlib, reposant sur des LLM ouverts (via ILaaS et Albert : principalement qwen-3.6-35b-instruct & deepseek-v4-flash-0731). L'objectif pendant l'IA Jam était d'évaluer ces agents sur des benchmarks open source (miniF2F, PutnamBench) et de comparer les modèles habituellement proposés par ces APIs avec ceux, plus puissants, offerts pendant le hackathon. Objectif final : mesurer, en taux de preuves complétées et en coût par preuve, l'apport réel des modèles « frontière » sur notre agent, afin de guider l'évolution du stack.

## Outillages utilisés

Harnais Pi minimaliste : quelques consignes de recherche maths/Lean dans AGENTS.md, le reste des extensions/configuration dédié à la sécurité (par exemple, empêcher l'agent de modifier l'énoncé pour le rendre plus facile). L'agent construit itérativement les preuves en les faisant vérifier par le noyau Lean et les ajuste en fonction du retour du compilateur. Voir https://github.com/Cluster-SequoIA-pole-ingenieurs/lean-agent/tree/Mini2F_benchmark pour plus de détails.

## Résultats obtenus

Sans guidage humain, Kimi K3 (high reasoning) a résolu 224/244 problèmes de test de miniF2F (91,8 %) en ~10 h ; après ré-essai des 20 plus difficiles à budget 1 h, 227/244 (93,0 %). Meilleur que des systèmes spécialisés (Kimina-Prover Preview 80,7 %, DeepSeek-Prover-V2-671B 88,0 %) sortis il y a peine quelques mois, pour un budget d'inférence et un temps de développement bien moindres.

***

# LLM utilisé(s)

Kimi K3 (mode high reasoning) — seul LLM utilisé pendant la session ; Mistral n'a pas été employé.

## points forts

Performances remarquables pour un LLM généraliste : 224/244 (91,8 %) sur miniF2F avec un harnais minimaliste, 93,0 % à budget 1 h.

## points faibles

Boucles de raisonnement dégénérées (répétitions « hmm hmm… », « of-of-of… ») : absentes les ~4 premières heures, fréquentes ensuite (70/639 blocs, fraction hmm ≈ 0,23), jusqu'à ~16 800 hmm dans un seul bloc — milliers de jetons gaspillés. Hallucinations sur l'inventaire des problèmes (4 « manquants » en réalité dans l'ensemble de validation, 9 tests oubliés après plusieurs compactions du contexte).

## suggestions

Pour le prochain hackathon, si les ressources le permettent, déployer une plus grande diversité de modèles, e.g. Amazon Ergo, serait appréciable.

***

# Infrastructure et offre API

## points forts

Débit de jetons satisfaisant hors périodes de saturation. Disponibilité suffisante avec une bonne configuration de retry côté harnais: je n'ai pas eu à relancer manuellement la recherche de preuves.  
Résolution rapide des problèmes constatés sur l'infra.

## points faibles

Périodes de saturation pendant la session.

***

# Organisation de la session

## points forts

Documentation et consignes claires. Bonne dynamique d'échange dans le salon Tchap. Merci pour cette initiative!

## points faibles

Ne travaillant pas les vendredis après-midi, le délai était un peu court entre l'acceptation des candidatures et le hackathon lui même.

## suggestions

Laisser l'accès aux modèles un peu plus longtemps si possible. 

***

### Raw feedback
* Merci beaucoup pour cette session d'experimentation!
* De mon côté, Uniquement Kimi K3 utilisé pendant l'IA Jam, pas Mistral. Pour mon cas d'usage, débit de token satisfaisant hors période de saturation. 1 seul agent utilisé, harnais Pi minimaliste (quelques consignes de recherche maths/Lean dans AGENTS.md, le reste des extensions et configurations surtout liées à la sécurité et à s'assurer que l'agent ne modifie pas le statement pour le rendre plus facile). En un seul prompt humain et équipé d'un harnais minimaliste, résolution en une dizaine d'heures de 224 des 244 problèmes de test du benchmark MiniF2F. Le budget indicatif de 20 minutes à 1 heure par problème, jugé insuffisant par l'agent sur les problèmes les plus complexes (type IMO), donc abandon précoce. Toujours plaisiant de voir qu'un LLM généraliste avec un bête harnais obtient des performances bien meilleures que des systèmes sortis à peine quelques mois plus tôt et eux, spécialistes de la formalisation et avec des budgets d'inférence bien plus importants. En attendant le prochain hackathon, retour sur Albert API pour savoir quelle performance atteint un modèle de la même époque mais un peu moins puissant (DeepSeek-V4-Flash).

* kimi-k3 : boucles de répétition. Pendant l'analyse d'un export de session (~23 h, 792 blocs de raisonnement), le modèle s'est mis à produire de longues boucles de jetons dégénérées (hmm hmm…, of-of-of…), jusqu'à ~16 800 hmm dans un seul bloc — zéro boucle sur les ~4 premières heures, très fréquentes ensuite (70/639 blocs, fraction hmm ≈ 0.23). Coût réel : des milliers de jetons de raisonnement gaspillés avant chaque appel d'outil, inflation du temps de résolution et du coût. D'autres participants ont-ils constaté ce phénomène sur leur cas d'usage ? Suggestions de Kimi lui même: plafonner le budget maxTokens de raisonnement à 16–32k au lieu de 64k, lever une détection de boucle dégénérée (fraction > ~25 % de tokens répétés) pour relancer le tour sur un contexte compacté, et démarrer une session neuve par problème plutôt qu'une session continue de plusieurs heures.


* Si voulez jeter un coup d'oeil à notre harnais, c'ets par ici: https://github.com/Cluster-SequoIA-pole-ingenieurs/lean-agent/tree/Mini2F_benchmark. Egalement, je ne sais pas si tout le monde est au courant ici mais des discussions portées par Massih-Reza Amini (CNRS Sciences Informatiques) sont en cours pour équiper les laboratoires mathématiques d'assistants de preuve souverains. Si vous êtes intéressés, n'hésitez pas à nous contacter pour apporter votre aide et éclairage.

### Detailed experimental results

* Toutefois, quelques hallucinations sur les problèmes à résoudre. D'après l'agent, 4 problèmes manquants alors qu'ils n'étaient pas listés dans la campagne de test (ils correspondent à l'ensemble de validation, auquel l'agent n'a pas accès localement, encodés dans ses poids?) et au contraire il avait oublié 9 problèmes de test (surement pas regardé à nouveau le JSON de campagne de test, et s'est basé sur la mémoire du contexte qui a été compacté plusieurs fois depuis la lecture initiale du JSON)

* Kimi K3 (high reasoning, acacia, lean_check timeout max 120s): First pass: 224/244 solved = 91.8% success rate with a budget of 20 minutes per theorem. After re-trying for 1 hour per theorem the 20 most difficult problems where the agent initially failed, 3 more theorems were successfully proved (→ 227/244 = 93.0% success rate). For the remaining 17 problems, no single obstacle dominated: they fail on a combination of automation ceilings (no decision procedures for unbounded-quantifier reasoning), gaps in Mathlib's API depth (cube roots, quadratic-irrationality, polynomial root bookkeeping, trig root isolation), and olympiad-grade proof lengths (1-page proofs expanding to 1–3 h of interactive compile–repair cycles per theorem). Possible mitigations: raise the per-theorem budget specifically for this hard tail; pre-invest in the identified missing Mathlib lemma families (each closed gap unblocks several problems); use structured single-pass proof designs instead of incremental tactic search; and add harness-level validation to eliminate the ~10% of checks currently wasted on agent generation artifacts. Performance superior to highly specialized systems such as kimina-Prover Preview (80.7%, released in April 2025, built on Qwen2.5-72B) and DeepSeek-Prover-V2-671B (88.0%, 8192 passes, released in April 2025, built on DeepSeek-V3-Base) and close to AlphaProof system (96.3 % for 2 TPU minutes up to 99.6% for 500 TPU days, released in June 2025)

* Exposure to minif2f proofs during pre-training or SFT ? Answer from Kimi K3: "All MiniF2F problems are drawn from public competitions. Their informal proofs are in any web-scale pretraining corpus. Throughout this campaign I consistently knew the expected answer and the classical solution sketch before proving anything (e.g., "2520 is the divisor-maximizer", "f is quasi-linear hence f(1982) = 660", "use descent mod 5 with √8 conjugates"). That recognition clearly shaped proof strategy choices. Yet, likely partial exposure to their formal Lean proofs (MiniF2F's Lean split ships statements only). However, public materials containing formalized proofs of subsets of these problems exist: community solution repos, the miniF2F Isabelle/Metamath/HOL-Light proofs from the 2021 paper, and assorted model-generated proof dumps that have circulated publicly. It is plausible some of these were in my training data, but I cannot confirm which or how many. No proof was emitted memorized. Every single proof was built iteratively against the checker — frequently guessing wrong Mathlib lemma names and arities first. The 93% success rate measures problem-solving from remembered informal mathematics + Lean mechanization skills, not from memorized formal proofs."

### Feedback from other participants
* D'après Cyril Letrouit (CNRS? Labo math Orsay), 90% des matheux n'ont pas les connaissances informatiques pour monter un harnais sur un LLM.
* [Open Math Harness](https://github.com/openmathmodel/open-math-harness): built for everyday math. Instance sur invitation ?

### Impressions générales

* Session fructueuse et plaisante. La démonstration la plus frappante : un LLM généraliste équipé d'un simple harnais surpasse des systèmes spécialisés de la formalisation, sortis quelques mois plus tôt, avec des budgets d'inférence bien plus importants.
* Piste d'approfondissement : étendre l'audit formel aux réclamations de papiers de Machine Learning (type Trackio + Lean, ex. « Attention Is All You Need ») pour élargir la cible vers les chercheurs ML, au-delà des benchmarks olympiades.
* Suite : retour sur Albert API (DeepSeek-V4-Flash) pour isoler la part de performance imputable au modèle.
* Open Math Harness à explorer (instance sur invitation ?).