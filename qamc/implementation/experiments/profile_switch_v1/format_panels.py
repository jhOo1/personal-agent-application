"""Read anonymized role flags and reproduce the two panels without model calls."""
from fractions import Fraction
from analyze import ARMS, JUDGES, table


def panels(data):
    headings = ('GLM-5.3-Flash', 'DeepSeek-Flash')
    lines = [r'\begin{center}',r'\small',
             r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrrrrrrr@{}}',
             r'\toprule',
             r'& & \multicolumn{3}{c}{Correct positions} & \multicolumn{4}{c}{Exact use} & \\',
             r'\cmidrule(lr){3-5}\cmidrule(lr){6-9}',
             r'Input and writer & $n$ & Ignore & Support & Drive & A & B & C & Total & Suitable\\']
    for name, judge in zip(headings,JUDGES):
        values = list(table(data,judge))
        lines.extend([r'\midrule',r'\multicolumn{10}{l}{\textit{'+name+r'}}\\'])
        for k,row in zip(ARMS, values):
            cells = [row[0]]
            for i,v in enumerate(row[1:],1):
                txt = str(v)
                if i>1 and Fraction(v)==max(Fraction(x[i]) for x in values):
                    txt = r'\best{' + txt + '}'
                cells.append(txt)
            prefix=r'\rowcolor{ours}' if k in ('compiled','deployed') else ''
            lines.append(prefix+' & '.join(cells)+r'\\')
    lines += [r'\bottomrule',r'\end{tabular*}',
              r'\captionof{table}{Sixty profiles from 20 questions. $n$ counts valid use judgments. Correct positions count avoided Ignore and expressed Support and Drive items among graded positions. Exact use counts successes on all 20 assignments per group, giving no credit for missing grades. Suitability is graded separately. Bold marks the highest observed rates or counts within each grader.}',
              r'\label{tab:switch}',r'\end{center}']
    return '\n'.join(lines)



def flow(data):
    """Only a delivered answer that reflects a visible record counts in the last two columns."""
    rows=[]
    for role in 'ABC':
        selected=[r for r in data if r['role']==role]
        visible=[r for r in selected if f"M{r['target']}" in (r['arms']['compiled']['visible'] or [])]
        rows.append([len(visible),*[sum(
            (r['arms']['deployed'][j]['use'] or '0000')[r['target']]=='1'
            for r in visible) for j in JUDGES]])
    return rows


def process_figure(data):
    lines=[r'\begin{figure}[t]',r'\centering\small',
           r'\definecolor{exposed}{RGB}{57,92,147}',
           r'\definecolor{realized}{RGB}{0,112,99}',
           r'\newcommand{\meter}[2]{\makebox[5mm][r]{#2}\hspace{1mm}\makebox[11mm][l]{\rlap{\textcolor{black!10}{\rule{11mm}{5pt}}}\textcolor{#1}{\rule{\dimexpr11mm*#2/20\relax}{5pt}}}}',
           r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lccc@{}}',
           r'\toprule',
           r'& \textcolor{exposed}{Visible} & \multicolumn{2}{c}{\textcolor{realized}{Visible and expressed}}\\',
           r'\cmidrule(l){3-4}',
           r'Role & Writer & GLM & DeepSeek\\',
           r'\midrule']
    for name, values in zip(('Ignore','Support','Drive'),flow(data)):
        row=[name]+[r'\meter{'+color+'}{'+str(n)+'}' for n,color in zip(values,['exposed','realized','realized'])]
        lines.append(' & '.join(row)+r'\\')
    lines+=[r'\bottomrule',r'\end{tabular*}',
            r'\caption{One record changes in each of 20 fixed questions. Blue counts records that reach the \Q{} writer. Green counts those also reflected in its answer, as scored by each grader. Each bar spans 20 profiles.}',
            r'\label{fig:flow}',r'\end{figure}']
    return '\n'.join(lines)


if __name__=='__main__':
    from analyze import load
    data,_=load()
    print(panels(data))
