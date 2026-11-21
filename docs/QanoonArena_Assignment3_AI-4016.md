## National University of Computer and Emerging Sciences, Islamabad

FAST School of Computing AI-4016 Agentic AI | Fall 2026

## Assignment 3: QanoonArena

Build a legal chatbot for Pakistani law, compete on a leaderboard, and contribute to one class

research paper

Instructor: Muhammad Owais Idrees | Group assignment | Total marks: 100

## 1. In Short

In this assignment your group builds a chatbot that answers questions about Pakistani law. You will make it better in two ways: by giving it a memory, and by fine-tuning (training) the model. You will also monitor everything it does, so you can show exactly why it gave each answer.

All groups are tested on the same secret questions at the end, and a leaderboard ranks every group. Groups that beat the basic chatbot get extra marks.

Each group is given a different combination of memory type and training type. When all groups' results are put together, they answer one research question: for a small AI model, which helps more, a better memory or fine-tuning? Your results will be used in a research paper, and your name will appear in it.

| Item | Detail |
| --- | --- |
| Course | AI-4016 Agentic AI, Fall 2026 |
| Group size | 3 students (4 only with instructor approval) |
| Total marks | 100 |
| Topics covered | Memory and state, fine-tuning (LoRA, DPO), observability and AgentOps |

## 2. What You Will Build

You will build a legal assistant chatbot with LangGraph. A user describes their problem over several messages, and the chatbot answers using Pakistani laws and court judgments. The instructor gives you the law documents: seven Acts from the official Pakistan Code (Pakistan Penal Code, Code of Civil Procedure, Contract Act, Limitation Act, Specific Relief Act, Transfer of Property Act and Arms Act) and a set of Sindh High Court judgments. You may not add any other documents.

Here is the kind of conversation your chatbot must handle:

| Turn | User says | What a good chatbot does |
| --- | --- | --- |
| 1 | "Someone took my mobile phone from my shop on 3 March 2025." | Notes the facts: a phone was taken, from a shop, on 3 March 2025. |
| 2 | "I know who did it. It was my neighbour." Notes that the person is known. |   |
| 3 | "Which law applies, and can I file an FIR?" | Remembers turns 1 and 2, names the relevant sections of the Pakistan Penal Code and the Code of Criminal Procedure, and cites them exactly. |

*AI-4016 Assignment 3 | Page 1*


Turn 3 shows why the chatbot needs memory: the question only makes sense if it remembers what the user said earlier.

A good answer always does three things:

- 1. Answers correctly.

- 2. Cites its source, for example a section number or the name of a court case.

- 3. Says "I am not sure" when the documents do not contain the answer, instead of making something up.

The test questions come in five types:

| Type | Example of what it tests |
| --- | --- |
| T1 Law questions | "What does Section 302 of the Pakistan Penal Code say?" |
| T2 Court case questions | "What did the Sindh High Court decide in a given case?" |
| T3 Multi-message conversations | Using facts the user gave several messages earlier |
| T4 Amendment history | "Has this section been amended, and when?", about a section named several messages earlier |
|   | T5 Questions it should refuse Questions the documents cannot answer, or where two laws conflict |

## 3. Your Four Versions

Every group builds four versions of the same chatbot and compares them. This is how you prove whether your memory and your training actually helped.

## 3.1 You get two assignments by lottery

One memory type:

| Code | Memory type | In simple words |
| --- | --- | --- |
| M1 | Summary memory | After every message, the bot rewrites a short summary of the conversation so far. |
| M2 | Fact memory | The bot picks out key facts (names, dates, offence, sections) and stores them in a table. |
| M3 |   | Timeline memory The bot stores facts and law versions with dates, so it knows which law applied when. |

## One training type:

| Code | Training type | In simple words |
| --- | --- | --- |
| A1 | Fine-tuning (SFT) | Train the model on example questions with correct answers and citations. |
| A2 |   | Fine-tuning + DPO Do A1, then also train the model to prefer correct citations over wrong ones. |

## 3.2 You build four versions

You combine your two assignments with the basic versions. M0 means no memory (the bot sees only the last few messages). A0 means no training (the model as downloaded).


Example. Suppose your group draws M2 (fact memory) and A1 (fine-tuning). You build:

|   | No training (A0) | With your training (A1) |
| --- | --- | --- |
| No memory (M0) | Version 1: the basic chatbot | Version 3: training only |
| With your memory (M2) | Version 2: memory only | Version 4: memory and training |

Comparing the four versions tells you: did memory help? Did training help? Did using both help even more, or not?

Version 1 (the basic chatbot) is the same for every group. This is called the baseline, and everyone's score is compared against it.

## 4. What You Have to Do, Step by Step

## Step 1: Write Test Questions (10 marks)

What to do: Write 10 short conversations, 2 of each type T1 to T5. For each one, write the correct answer and the exact section or court case that supports it. Then check 10 conversations written by another group and mark each as accept, fix or reject.

Why: Good conversations are added to the secret final test, so the test is built partly by the class. Your own conversations are not used to score your group.

Submit: contrib/<group_id>.jsonl and review/<group_id>.csv.

Marks: correct format and correct sources (4), memory and date questions that really need earlier messages or dates (3), careful review of the other group's work (3).

## Step 2: Build Your Memory (13 marks)

What to do: Build your assigned memory type (M1, M2 or M3) as two LangGraph nodes: one that reads from memory before the bot answers, and one that writes to memory after it answers. You must be able to switch the memory off (M0) without changing anything else.

Write down your memory rules: what gets saved, when, and what is never saved. Only useful facts go into memory; tool outputs and search results do not.

Submit: the code in agent/memory/, and a one-page MEMORY.md with your rules and 3 example conversations showing the memory working, including one where the user corrects an earlier fact.

Marks: memory works and can be switched off (6), clear written rules (3), handles corrections or keeps the summary accurate (4).

## Step 3: Train Your Model (12 marks)

What to do: Fine-tune the given model with QLoRA using the training questions provided. If you drew A2, also build pairs of good and bad answers (good = correct citation, bad = wrong citation) and train with DPO.


Never train on the test questions or the questions written by other groups; the system checks for this automatically.

Submit: the trained adapter (Hugging Face or Google Drive link) and a MODEL_CARD.md showing your training settings, training loss graph, GPU used, training time and examples of mistakes.

Marks: the model trains and works in the chatbot (6), the training data steps are clear and repeatable (3), complete model card (3).

## Step 4: Monitor Your Chatbot (20 marks)

What to do: Use Langfuse or Arize Phoenix (both free) to record a trace of every message: what was read from memory, what documents were found, what the model answered, how many tokens it used and how long it took.

- 1. Record traces for every run of all four versions.

- 2. Add a citation checker that flags any answer citing a section that was not in the documents the bot found.

- 3. Add an automatic test that runs 30 practice conversations whenever you change your code, and warns you if the score drops by more than 2 points.

- 4. Make a dashboard comparing your four versions on score, tokens, speed and wrong citations.

- 5. Label 60 mistakes from your traces with the error codes given in Section 9.

Submit: the trace export file, a screenshot of the dashboard, and ERRORS.csv with your 60 labelled mistakes.

Marks: complete traces (6), citation checker (3), automatic test (4), dashboard (3), labelled mistakes (4).

## Step 5: Run Your Experiments (20 marks)

What to do: Run all four versions 3 times each, with the 3 fixed random seeds, on the practice questions and later on the secret questions. The evaluation script records every answer in one results file per run.

Then answer, using numbers from your results:

- 1. How much did memory help? How much did training help? Did using both together help more than either alone?

- 2. Try one change inside your memory (for example, a smaller or larger memory size) and report what happened.

- 3. Report the cost of each version: tokens per message, response time, and GPU hours spent on training.

Submit: the results/ folder, unchanged, as produced by the evaluation script.


Marks: complete results for all 4 versions × 3 runs (8), clear comparison with error bars (6), your memory experiment (6).

## Step 6: Write Your Paper Section (15 marks)

What to do: Write a 3-page report in the given LaTeX template. It should explain how you built your memory and trained your model, show your results tables, discuss your mistakes with 2 example traces (one success, one failure), and state the limitations.

End with one line per member saying what that member did. The viva will check this.

Submit: the PDF and its LaTeX source.

Marks: method explained clearly enough to repeat (5), results tables match your results files (4), analysis of mistakes (4), honest limitations (2).

## 5. The Competition: QanoonArena (10 marks + up to 5 bonus)

How it works. Near the end, the secret test questions are released for 48 hours. You run your chatbot on them and submit the answers along with your traces. The instructor marks them against the correct answers, which are never released. The leaderboard is then published.

How your score is calculated. Each answer earns points in five areas. Your final score is out of 100:

| Area |   | Weight What it means |
| --- | --- | --- |
| Correct answer | 35% | Was the answer right? |
| Correct citation | 20% | Did it cite the right section or case, and no wrong ones? |
| Knowing when to refuse | 15% | Did it say "I am not sure" only when it should? |
| Using memory | 15% | Did it correctly use facts from earlier messages? |
| Efficiency | 15% | Did it use fewer tokens than the basic chatbot? |

## Two leaderboards.

- Main leaderboard (for marks): your best of the four versions, under the fixed rules. These results go into the paper.

- Open leaderboard (bonus only): you may submit one extra version with any tricks you like, as long as you use the same model and the same law documents.

## Marks.

| How you did | Marks |
| --- | --- |
| Beat the basic chatbot by 5 points or more | 6 |
| Beat it by 2 to 5 points | 4 |
| Beat it by up to 2 points | 2 |
| Ranked first among groups with the same memory and training types | +4 (others +2) |
| Bonus: top 3 on the open leaderboard | +5 / +3 / +2 |


The total can never exceed 100. The instructor re-runs 10% of your answers from your code; if they do not match, your competition marks are zero.

## 6. Why This Matters: One Research Paper from the Whole Class

One group alone can only test one memory type and one training type. But if every group follows the same rules, the class together tests all 12 combinations, and each combination is built by more than one group. This is enough evidence for a research paper on legal AI for Pakistan.

That is why some rules are strict: everyone uses the same model, the same documents and the same results format. If you change these, your results cannot be combined with the others.

Every student who contributes is acknowledged by name in the paper. Students whose work meets the quality bar and who help with the final analysis are invited to be co-authors. A version that scores lower than the basic chatbot is still a useful result for the paper and does not lose you any marks outside the competition.

## 7. Rules You Must Follow

Keep these the same as everyone else. They are set in harness/config.yaml:

- the AI model given by the instructor;

- the law documents and the document search settings;

- the maximum prompt length and the answer settings;

- the training limits (number of epochs, LoRA size, number of training examples);

- the 3 random seeds.

If you must change any of these, write it in DEVIATIONS.md with the reason. Unreported changes remove your results from the paper and cost you the Step 5 marks.

## Be honest.

- Every answer you submit must come from your code. Never edit answers by hand.

- Never use the test questions, or other groups' questions, for training or tuning.

- Never share your competition answers with other groups.

- You may use AI coding assistants, but you must understand every line, because the viva will test it.

Use responsibly. The chatbot is a student research project, not legal advice. Every answer must show the disclaimer included in the starter code. The law documents are for this course only; do not share them outside it.

Your consent. Your results are used in the paper only if you agree, using the consent form on Google Classroom. Saying no does not affect your marks.


## 8. Dates and Submission

| What | When |
| --- | --- |
| Assignment released, with starter code | 20 November 2026 |
| Step 1 (test questions) due | 24 November 2026 |
| Secret test questions released (48 hours) | 28 November 2026 |
| Final submission, 11:59 PM | 30 November 2026 |
| Viva | After submission; each member is questioned separately |

How to submit. One member submits for the whole group on Google Classroom: a link to your code repository, the results/ folder, the trace export file and your report PDF.

Starter code. The instructor provides the law documents, the practice questions, the evaluation script, the trace exporter and the LaTeX template, all in the harness/ folder. Do not change anything in harness/; put all your own work in agent/.

Final marks. Your total out of 100 is multiplied by your viva score (0 to 1).

## 9. Words You Need to Know

| Word | Meaning |
| --- | --- |
| Baseline | The basic chatbot (no memory, no training). Everyone is compared against it. |
| Memory | Information the bot deliberately keeps from earlier messages to use later. |
| Fine-tuning (SFT) | Training a model further on example questions with correct answers. |
| QLoRA | A cheap way to fine-tune: only small add-on weights are trained, so it fits on a free Colab GPU. |
| DPO | Training that shows the model a good answer and a bad answer, so it learns to prefer the good one. |
| Adapter | The small file of trained weights that QLoRA produces. |
| Trace | A record of everything the bot did for one message: memory read, documents found, answer, tokens and time. |
| Seed | A number that fixes the randomness, so a run can be repeated exactly. |
| Tokens | The pieces of text a model reads and writes; more tokens means more cost and time. |
| Citation | The section number or court case the answer is based on. |


Error codes for Step 4. Give each mistake one code:

| Code | Mistake |
| --- | --- |
| E1 | Did not find the right document |
| E2 | Gave the wrong amendment, or an old version of the law |
| E3 | Forgot a fact from an earlier message |
| E4 | Used a wrong or outdated fact from memory |
| E5 | Cited a section or case that does not support the answer, or does not exist |
| E6 | Answered when it should have said "I am not sure" |
| E7 | Said "I am not sure" when it could have answered |
| E8 | Answer in the wrong format |

## 10. Marks Summary

| Step | Task | Marks |
| --- | --- | --- |
| 1 | Write test questions | 10 |
| 2 | Build your memory | 13 |
| 3 | Train your model | 12 |
| 4 | Monitor your chatbot | 20 |
| 5 | Run your experiments | 20 |
| – | Competition (+ up to 5 bonus) | 10 |
| 6 | Write your paper section | 15 |
|   | Total (multiplied by the viva score) | 100 |
