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


if __name__=='__main__':
    from analyze import load
    data,_=load()
    print(panels(data))
