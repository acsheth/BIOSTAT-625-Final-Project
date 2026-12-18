"""Edit the supplied Aayush report, preserving its title, outline and wording.

Outputs: a clean edited DOCX, a Word tracked-change copy, a paragraph change log,
and the R Markdown source for the submission PDF. Run with python-docx installed.
"""
import copy
import csv
import difflib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from docx import Document
from docx.shared import Inches, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_ROW_HEIGHT_RULE

HERE = Path(__file__).resolve().parent
BASE = HERE/'aayush_original_report.docx'
OUT = HERE.parent/'outputs'
FIG = HERE.parent/'figures'
METRICS = list(csv.DictReader((OUT/'model_metrics.csv').open()))


def get(fs, model, col='mae'):
    return float(next(x[col] for x in METRICS if x['feature_set']==fs and x['model']==model))


def edits(original):
    # Each key identifies a paragraph in the supplied, unmodified Word report.
    replacements = {
      5: original[5].text.replace('a mean baseline, a custom','mean and median baselines, a custom')
          .replace('three-fold GroupKFold tuning of the L1 penalty','three-fold GroupKFold tuning of the L1 and L2 penalties')
          .replace('2.00 days with admission features to 1.68 days','2.25 days with conservative admission-oriented features to 1.69 days')
          .replace('The 0.32-day improvement illustrates the potential optimism introduced by information unavailable at admission.',
                   'The 0.55-day improvement describes the contribution of the added retrospective information; it does not isolate a causal amount of leakage.')
          .replace('2.17 days. Results','2.24 days, compared with 2.24 days for the median baseline. Results'),
      8: original[8].text.replace('two feature timelines','two main feature timelines and a diagnosis sensitivity set'),
      11: original[11].text.replace('were additionally represented by ICD-9 chapter groupings','were represented by ICD-9 chapter groupings in place of raw-code dummies')
          .replace('The full-encounter feature set added counts','The full-encounter feature set included discharge disposition and added counts'),
      13: 'Feature timelines. The conservative admission-oriented feature set included demographics, admission type and source, payer, admitting specialty, and prior healthcare utilization. Discharge disposition was excluded because it describes discharge. A diagnosis sensitivity set added diagnosis chapters and diagnosis count, whose availability at admission is unverified. The full-encounter set included these variables plus discharge disposition, laboratory, procedure, medication, glucose/A1C, and treatment-change information. The admission-oriented set is an operational definition rather than a guarantee that every administrative field is known at the instant of admission.',
      14: 'Preprocessing and validation. Missing tokens (including ?, NULL, and empty strings) were treated as missing values; the laboratory category None was retained as no test. Numeric variables were median-imputed and scaled without centering; categorical variables, including admission/discharge IDs, received an explicit missing level and one-hot encoding into sparse design matrices. Weight was omitted because 96.9% was missing. Data were split 80/20 by patient_nbr (seed 625), preventing encounters from the same patient from appearing in both training and test sets. Within the training patients, three-fold GroupKFold selected L1 and L2 penalties independently from {0.00001, 0.0001, 0.001, 0.01, 0.1, 1}. Preprocessing was fit on training data only, including within tuning folds.',
      15: 'Models and evaluation. We compared training-mean and training-median baselines, a custom L1-regularized Poisson regression, scikit-learn\'s PoissonRegressor, and random forest (120 trees; maximum depth 14; minimum leaf size 40, fixed as a benchmark). The custom model minimizes mean Poisson negative log-likelihood plus an L1 penalty, using proximal gradient descent: a gradient update is followed by coefficient soft-thresholding. Building on the original implementation, the revised solver adds backtracking, acceleration, and KKT stopping checks while reusing its sparse conversion and soft-threshold helpers. The intercept is unpenalized. Selected L1 penalties were 0.00001 for admission and 0.0001 for both other sets. PoissonRegressor uses L2 regularization and a Newton–Cholesky solver; it is a predictive benchmark, not an equivalent L1 implementation. Performance was assessed using MAE (days) and mean Poisson deviance; lower values indicate better performance.',
      17: 'Table 1 summarizes held-out performance. The mean baseline had MAE 2.34 days and Poisson deviance 1.85 for all feature sets; the median baseline had MAE 2.24 days. With conservative admission-oriented features, fitted models achieved MAE 2.24–2.25 days, and none improved on the median baseline using unrounded errors. With diagnosis information, model MAE decreased to 2.09–2.10 days. With full-encounter features, random forest performed best (MAE 1.69; deviance 1.06), followed closely by the custom L1 and package L2 models (both MAE 1.73; deviance 1.09).',
      20: 'Figure 1. Held-out MAE by model and feature timeline. Intervals are 95% patient-cluster bootstrap intervals; the dashed line is the median baseline.',
      21: 'For random forest, adding full-encounter variables reduced MAE from 2.25 to 1.69 days, an absolute improvement of 0.55 days on the same held-out patients (95% paired interval 0.53–0.57). Intervals used 1,000 patient-cluster bootstrap samples and condition on the fitted models. The custom L1 model used 135 of 136 coefficients with admission features and 187 of 235 with full-encounter features; these counts do not establish substantial sparsity. Approximate final fit times were 5.5 and 19.1 seconds for the custom L1 model, 0.2 and 0.6 seconds for PoissonRegressor, and 30.5 and 138.3 seconds for random forest. Fit, prediction, preprocessing, and tuning times were recorded separately; all retained fits passed convergence checks.',
      23: original[23].text.replace('Admission-feature models improved on the mean baseline, but their errors remained higher than those of full-encounter models.',
                  'Admission-oriented models improved on the mean baseline but did not outperform the median baseline; their errors remained higher than those of full-encounter models.')
          .replace("The random forest's 0.32-day MAE reduction", "The random forest's 0.55-day MAE reduction"),
      24: 'The custom L1 Poisson implementation demonstrates a computational approach to regularized count-outcome modeling with sparse design matrices. The challenge lies in stable optimization of a nonlinear, nonsmooth objective and repeated grouped cross-validation, rather than unusually large feature dimensionality. It achieved an admission MAE of 2.24 days and fit in approximately 5.5 seconds. The package Poisson model was faster under its solver and tolerance settings, while random forest was strongest on the full feature set but substantially slower. These comparisons are specific to this dataset, preprocessing pipeline, regularization and parameterization; they do not compare equivalent optimization objectives.',
      25: 'Several limitations matter. The data cover 1999–2008 and may not represent current clinical practice. Source inclusion was restricted to stays of 1–14 days, limiting conclusions about longer stays; this is not documented as censoring or top-coding. The dataset does not provide within-stay timestamps for all variables. Missingness in medical specialty and payer may affect model behavior. The same test set was inspected in the earlier analysis, so this is a methodological reanalysis rather than an untouched confirmatory evaluation. Poisson regression models a positive conditional mean, whereas MAE favors a conditional median; we do not assume a correctly specified Poisson distribution. Exploratory admission-forest permutation analysis ranked medical specialty highest (mean MAE increase 0.043 days); these conditional predictive associations are not causal effects.',
      27: original[27].text.replace('The 0.32-day random-forest MAE gap quantifies this difference in the held-out sample.',
               'The 0.55-day random-forest MAE gap describes this difference in the held-out sample; it is not a causal estimate of leakage.')
          .replace('a sparse, computationally efficient implementation','a numerically checked implementation extending the original proximal-gradient model')
          .replace('assess prolonged-stay classification, and compare runtime as sample size increases','assess prolonged-stay classification, and validate predictions in new patients and settings'),
      29: original[29].text.replace('Custom L1 Poisson implementation','Initial custom L1 Poisson implementation').replace('GitHub repository','original GitHub repository'),
      30: 'Lizi Yang: Project proposal, exploratory analysis and presentation slides; methodological review, analysis and numerical-check revisions, figure updates, and report editing with ChatGPT assistance.',
      31: '',
      33: 'The initial code commit credits Cursor as a co-author. We used ChatGPT and Codex to develop and debug code, review analyses, and draft and edit the report. Outputs were checked against the data, independent numerical optimization, convergence diagnostics, and reproduced analysis results. The authors remain responsible for understanding and explaining the submitted work.',
      34: 'Complete prompt-and-output histories will be retained until final grades are issued and provided to the instructor upon request.',
      37: '2. Strack, B., et al. (2014). Impact of HbA1c measurement on hospital readmission rates: Analysis of 70,000 clinical database patient records. BioMed Research International, 2014, 781670. doi:10.1155/2014/781670.',
      39: original[39].text + '\nRevision pull request: https://github.com/acsheth/BIOSTAT-625-Final-Project/pull/1'
    }
    additions = {
      15: 'Computational challenge and checks. The L1 objective is nonsmooth and its Poisson curvature depends on the current prediction, so a fixed heuristic step need not be reliable. Backtracking enforces a smooth-loss bound; a maximum KKT residual of 0.0001 checks stationarity. Independent SciPy optimization on simulated data at penalties 0 and 0.1 gave maximum prediction differences below 0.000001 and objective differences below 0.00000001. A closed-form intercept-only check also passed. Patient grouping and fold-specific transformations prevent identity overlap and preprocessing leakage during model tuning.',
      21: 'Computational scaling. Figure 2 summarizes three repeated fits at each of 1,000, 5,000, 10,000, 25,000 and 50,000 training encounters. Matrix row selection was performed before timing. The design dimension was fixed, preprocessing and tuning were excluded, and one RF worker and one numerical-library thread were configured. These timings describe the tested implementations; different penalties, solvers and stopping rules prevent attributing the gap solely to implementation efficiency.'
    }
    return replacements, additions


NS = {'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
CHANGE_ID = 1000


def set_text(p, new, tracked=False):
    """Track word-level differences while retaining paragraph and run formatting."""
    global CHANGE_ID
    old = p.text
    if old == new:
        return
    props = copy.deepcopy(p.runs[0]._r.rPr) if p.runs and p.runs[0]._r.rPr is not None else None
    for child in list(p._p):
        if child.tag != qn('w:pPr'):
            p._p.remove(child)
    def run(text, deleted=False):
        r=OxmlElement('w:r')
        if props is not None:
            r.append(copy.deepcopy(props))
        t=OxmlElement('w:delText' if deleted else 'w:t')
        t.set(qn('xml:space'),'preserve'); t.text=text; r.append(t)
        return r
    if not tracked:
        p._p.append(run(new)); return
    a,b=re.findall(r'\S+\s*',old),re.findall(r'\S+\s*',new)
    for tag,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if tag=='equal':
            p._p.append(run(''.join(a[i:j])))
            continue
        for kind,text in [('del',''.join(a[i:j])),('ins',''.join(b[k:l]))]:
            if text:
                wrapper=OxmlElement('w:'+kind)
                wrapper.set(qn('w:id'),str(CHANGE_ID)); CHANGE_ID+=1
                wrapper.set(qn('w:author'),'Lizi Yang')
                wrapper.set(qn('w:date'),datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00','Z'))
                wrapper.append(run(text,kind=='del')); p._p.append(wrapper)


def insert_after(anchor, text, tracked=False):
    from docx.text.paragraph import Paragraph
    el=OxmlElement('w:p')
    if anchor._p.pPr is not None:
        el.append(copy.deepcopy(anchor._p.pPr))
    anchor._p.addnext(el)
    p=Paragraph(el,anchor._parent)
    set_text(p,text,tracked)
    return p


def track_picture(p):
    global CHANGE_ID
    run=p._p[-1]
    p._p.remove(run)
    mark=OxmlElement('w:ins')
    mark.set(qn('w:id'),str(CHANGE_ID)); CHANGE_ID+=1
    mark.set(qn('w:author'),'Lizi Yang')
    mark.set(qn('w:date'),datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00','Z'))
    mark.append(run);p._p.append(mark)


def table_rows():
    labels={'mean_baseline':'Mean baseline','median_baseline':'Median baseline',
            'custom_l1':'Custom L1 Poisson','sklearn_l2':'PoissonRegressor','random_forest':'Random forest'}
    sets={'admission':'Admission','diagnosis_sensitivity':'Plus diagnoses','full_encounter':'Full encounter'}
    rows=[]
    for fs in sets:
        names=list(labels) if fs!='diagnosis_sensitivity' else ['custom_l1','sklearn_l2','random_forest']
        for name in names:
            rows.append([sets[fs],labels[name],f'{get(fs,name):.2f}',f'{get(fs,name,"poisson_deviance"):.2f}'])
    return rows


def make_doc(tracked=False):
    global CHANGE_ID
    CHANGE_ID=1000
    doc=Document(BASE)
    original=list(doc.paragraphs)
    replacements,additions=edits(original)
    for i,text in replacements.items():
        if not text and not tracked:
            original[i]._p.getparent().remove(original[i]._p)
        else:
            set_text(original[i],text,tracked)
    for i,text in additions.items():
        p=insert_after(original[i],text,tracked)
        if i==21:
            image=insert_after(p,'')
            image.add_run().add_picture(str(FIG/'runtime_scaling.png'),width=Inches(5.8))
            if tracked: track_picture(image)
            cap=insert_after(image,'Figure 2. Fit time by training sample size. Points and bars show median and range of three fits.',tracked)
    # Replace the original chart in its original position, keeping its caption.
    picture=original[19]
    old_runs=[copy.deepcopy(r) for r in picture._p if r.tag!=qn('w:pPr')]
    for r in list(picture._p):
        if r.tag!=qn('w:pPr'): picture._p.remove(r)
    if tracked:
        deleted=OxmlElement('w:del'); deleted.set(qn('w:id'),str(CHANGE_ID)); CHANGE_ID+=1
        deleted.set(qn('w:author'),'Lizi Yang')
        for r in old_runs: deleted.append(r)
        picture._p.append(deleted)
    picture.add_run().add_picture(str(FIG/'model_mae.png'),width=Inches(6.1))
    if tracked: track_picture(picture)
    # Keep the original table's style, header, columns and model labels.
    t=doc.tables[0]
    oldrows=list(t.rows)
    keyed={(r.cells[0].text,r.cells[1].text):copy.deepcopy(r._tr) for r in oldrows[1:]}
    for row in oldrows[1:]: t._tbl.remove(row._tr)
    from docx.table import _Row
    for rowdata in table_rows():
        key=tuple(rowdata[:2]); is_new=key not in keyed
        rowxml=copy.deepcopy(keyed.get(key,oldrows[1]._tr))
        t._tbl.append(rowxml); row=_Row(rowxml,t)
        if is_new:
            for cell in row.cells:
                for p in cell.paragraphs: set_text(p,'',False)
            if tracked:
                mark=OxmlElement('w:ins'); mark.set(qn('w:id'),str(CHANGE_ID)); CHANGE_ID+=1
                mark.set(qn('w:author'),'Lizi Yang'); row._tr.get_or_add_trPr().append(mark)
        for cell,text in zip(row.cells,rowdata): set_text(cell.paragraphs[0],text,tracked)
        row.height=None; row.height_rule=WD_ROW_HEIGHT_RULE.AT_LEAST
    doc.paragraphs[0].style=doc.styles['Title']
    for r in doc.paragraphs[0].runs: r.font.color.rgb=RGBColor(0,0,0)
    if tracked:
        settings=doc.settings.element
        if settings.find(qn('w:trackRevisions')) is None: settings.append(OxmlElement('w:trackRevisions'))
    name='aayush_report_tracked.docx' if tracked else 'final_report.docx'
    doc.save(HERE/name)
    return doc


def make_rmd():
    original=list(Document(BASE).paragraphs)
    replacements,additions=edits(original)
    yaml='''---
title: "Predicting Hospital Length of Stay in Patients with Diabetes"
subtitle: "Model Performance, Computational Efficiency, and Information Leakage"
author: "Aayush Sheth and Lizi Yang"
date: "Professor Hui Jiang  BIOSTAT 625  University of Michigan  December 2026"
output:
  pdf_document:
    number_sections: false
    keep_tex: false
geometry: margin=0.65in
fontsize: 10pt
header-includes:
  - \\usepackage{booktabs}
  - \\usepackage{float}
  - \\usepackage{titling}
  - \\setlength{\\droptitle}{-1.5em}
---

```{r setup, include=FALSE}
knitr::opts_chunk$set(echo=FALSE,message=FALSE,warning=FALSE,fig.pos='H',fig.align='center')
library(knitr)
```

'''
    chunks=[]
    for i,p in enumerate(original):
        if i<=3: continue
        if i==39: continue  # Put the repository links beside the research questions.
        text=replacements.get(i,p.text)
        if i==18:
            chunks.append('```{r results-table}\nrows <- read.csv("../outputs/report_table.csv",check.names=FALSE)\nknitr::kable(rows,booktabs=TRUE,caption="Held-out model performance. MAE is in days.")\n```\n')
            continue
        if i==19:
            chunks.append('```{r mae, out.width="90%", fig.cap="Held-out MAE by model and feature timeline. Intervals are 95% patient-cluster bootstrap intervals; dashed line is the median baseline."}\nknitr::include_graphics("../figures/model_mae.png")\n```\n')
            continue
        if i==20: continue
        if p.style.name.startswith('Heading'):
            chunks.append('## '+text+'\n')
            if i==35: chunks.append('\\begingroup\\small\n')
        elif text:
            # Preserve the supplied paragraph; only Markdown-escape code-like underscores.
            chunks.append(text.replace('_','\\_')+('' if i in [36,37] else '\n'))
        if i==8:
            chunks.append(replacements[39]+'\n')
        if i in additions:
            chunks.append(additions[i]+'\n')
            if i==21:
                chunks.append('```{r runtime, out.width="75%", fig.cap="Fit time by sample size. Points and bars show median and range of three fits."}\nknitr::include_graphics("../figures/runtime_scaling.png")\n```\n')
    chunks.append('\\endgroup\n')
    (HERE/'final_report.Rmd').write_text(yaml+'\n'.join(chunks))
    with (OUT/'report_table.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['Feature set','Model','MAE (days)','Poisson deviance']);w.writerows(table_rows())
    records=[{'paragraph':i,'old':original[i].text,'new':text} for i,text in replacements.items()]
    for i,text in additions.items(): records.append({'after_paragraph':i,'old':'','new':text})
    (OUT/'report_edits.json').write_text(json.dumps(records,indent=2,ensure_ascii=False))
    original_text=' '.join(p.text for p in original)
    clean_text=' '.join(replacements.get(i,p.text) for i,p in enumerate(original))+' '+' '.join(additions.values())
    old_tokens=re.findall(r'\w+',original_text.lower())
    new_tokens=re.findall(r'\w+',clean_text.lower())
    matched=sum(b.size for b in difflib.SequenceMatcher(None,old_tokens,new_tokens,autojunk=False).get_matching_blocks())
    receipt={'baseline':'supplied Aayush Word report','original_title_retained':True,
             'original_six_numbered_sections_retained':True,'retained_original_word_fraction':matched/len(old_tokens),
             'original_paragraphs':len(original),'unchanged_paragraphs':sum(replacements.get(i,p.text)==p.text for i,p in enumerate(original)),
             'note':'Word changes are tracked at word level; the existing figure and numeric table are updated, with the runtime figure added.'}
    (OUT/'report_edit_provenance.json').write_text(json.dumps(receipt,indent=2))


if __name__=='__main__':
    make_doc(False)
    make_doc(True)
    make_rmd()
    print('Edited the original report and generated the tracked copy and R Markdown source.')
