# Kaushal | Presentation notes

Prakhar Mishra · 230137003 · HBTU Kanpur · 14 December 2026

Allow about 8 minutes. Start the app before presenting.

## Slide 1

Open with a question. If a mathematics student forecasts sales using SQL, should a career tool recommend sales or analytics? I will use that example to show how the system works and where it can fail.

## Slide 2

Introduce the example. Show how a student can either enter skills directly or review extracted terms from a PDF or DOCX. Keep the market set to all supported markets.

## Slide 3

There are three sources, but only one supplies resumes. The research sample and the ranking catalogue have different purposes. The latter uses 2,999 ads across 34 roles.

## Slide 4

We normalized text and counted each skill once per document. For candidate pairs, a Jaccard similarity of at least 0.90 triggered the near-duplicate rule. We retained about 83.25 percent of input rows.

## Slide 5

The joint count is 22,492. Lift divides conditional frequency by overall frequency. Here it is about 1.06, so a large pair count does not necessarily imply a strong relationship.

## Slide 6

The model weights up to ten recurring terms per role. A required mention counts more than a preferred mention. We discount very common terms and use resume-family evidence when there is enough support.

## Slide 7

Explain the difference between 41.3 percent skill coverage and 37.7 percent fit. The latter combines 75 percent keyword coverage and 25 percent supporting evidence. The recommendation can misread the topic of a project as experience.

## Slide 8

Identical skill sets stayed on the same side of the train and test split. There were 98,829 training documents. The method still missed 11,052 hidden terms. This test does not estimate hiring success.

## Slide 9

Unemployment is a percentage of the labour force. Employment is a percentage of people aged 15 and older. During the demo switch to employment and select India. Neither metric counts vacancies for a particular role.

## Slide 10

India uses the same pay percentile across survey years. The US uses the ratio of annual medians. Survey methods and coding change. These are nominal estimates, not observed annual salaries for the exact job title.

## Slide 11

Close by asking the audience which term they would challenge. For validation, a future study should compare the rankings against independent reviewer judgments by market. If the live demo fails, use slides 6 and 7 to show the same comparison.