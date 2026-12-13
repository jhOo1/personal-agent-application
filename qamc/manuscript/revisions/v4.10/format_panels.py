"""Read anonymized role flags and reproduce the paper panels without model calls."""
from fractions import Fraction
if __package__:
    from .analyze import ARMS, JUDGES, table
else:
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


def mechanism(data):
    pairs=[]
    for k in ('empty','raw','off','compiled'):
        cells=[]
        for j in JUDGES:
            answers=[(r['target'],r['arms'][k][j]['use']) for r in data if r['role']=='C']
            assert len(answers)==20 and all(use for _,use in answers)
            n=sum(use[pos]=='1' for pos,use in answers)
            d=sum(use.count('1') for _,use in answers)-n
            cells.extend((n,d))
        pairs.append(cells)
    return pairs


def trade_figure(data):
    lines=[r'\begin{figure}[t]',r'\centering\small\setlength{\tabcolsep}{2pt}',
           r'\definecolor{drive}{RGB}{10,105,105}',
           r'\definecolor{extra}{RGB}{145,68,34}',
           r'\newcommand{\meter}[3]{\makebox[4mm][r]{#2}\hspace{.7mm}\makebox[9mm][l]{\rlap{\textcolor{black!9}{\rule{9mm}{5pt}}}\textcolor{#1}{\rule{\dimexpr9mm*#2/#3\relax}{5pt}}}}',
           r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lcccc@{}}',
           r'\toprule',
           r'& \multicolumn{2}{c}{GLM} & \multicolumn{2}{c}{DeepSeek}\\',
           r'\cmidrule(lr){2-3}\cmidrule(l){4-5}',
           r'Evidence & \textcolor{drive}{Drive} & \textcolor{extra}{Extra} & \textcolor{drive}{Drive} & \textcolor{extra}{Extra}\\',
           r'\midrule']
    for name, values in zip(('Empty','Full','Both off',r'\rowcolor{ours}Compiled'),mechanism(data)):
        row=[name]+[r'\meter{'+('drive' if i%2==0 else 'extra')+'}{'+str(n)+'}{'+('20' if i%2==0 else '60')+'}' for i,n in enumerate(values)]
        lines.append(' & '.join(row)+r'\\')
    lines+=[r'\bottomrule',r'\end{tabular*}',
            r'\caption{Preferences expressed by one fixed writer. Each request has one Drive item (20 total) and three Ignore items (60 total). Extra counts expressed Ignore items. Both off disables veto and projection.}',
            r'\label{fig:trade}',r'\end{figure}']
    return '\n'.join(lines)



def access(data,role,j):
    """Count the manipulated slot under the fixed writing conditions."""
    rows=[r for r in data if r['role']==role]
    visible=expressed=incidental=matched=0
    for r in rows:
        c=r['arms']['compiled']
        use=c[j]['use']
        slot=r['target']
        assert c['visible'] is not None and use
        sees=f'M{slot}' in c['visible']
        visible+=int(sees)
        expressed+=int(sees and use[slot]=='1')
        incidental+=int(not sees and use[slot]=='1')
        matched+=int(c['sha']==r['arms']['empty']['sha'])
    return visible,expressed,incidental,matched


def access_panel(data):
    lines=[r'\begin{center}',r'\small',
           r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrrrr@{}}',
           r'\toprule',
           r' & & & \multicolumn{2}{c}{GLM} & \multicolumn{2}{c}{DeepSeek}\\',
           r'\cmidrule(lr){4-5}\cmidrule(l){6-7}',
           r'Inserted record & Visible & Same answer & Exposed & Withheld & Exposed & Withheld\\',
           r'\midrule']
    for role,label in zip('ABC',('A. Ignore','B. Support','C. Drive')):
        rows=[access(data,role,j) for j in JUDGES]
        v,_,_,m=rows[0]
        cells=[label,str(v)+'/20',str(m)+'/20']
        for n,a,b,_ in rows:
            assert n==v
            cells.extend([f'{a}/{n}' if n else r'\NA', f'{b}/{20-n}' if n<20 else r'\NA'])
        lines.append(' & '.join(cells)+r'\\')
    lines+=[r'\bottomrule',r'\end{tabular*}',
            r'\captionof{table}{From a record to the answer. Visible counts compiled inputs containing the inserted record. Same answer counts verbatim matches with the planned empty control. For each grader we count how often the answer expresses the inserted preference, separately when the writer sees it and when the compiler withholds it. A dash denotes an empty group.}',
            r'\label{tab:exposed}',r'\end{center}']
    return '\n'.join(lines)


if __name__=='__main__':
    from analyze import load
    data,_=load()
    print(panels(data))
