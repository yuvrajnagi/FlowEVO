# festlim.py - FlowEvo Limit, Sum & Taylor Fallback Steps (lazy-loaded)
import festep as _fs
from festep import (
    _ceval, _eval_num_str, _fnum, _no, _norm, _ok,
    _ppoly, _qd, _qstr, _split, _st, _unpar,
)


def _deriv_one(s, v):
    import festcal
    ast = festcal._pcast(s)
    if ast is None:
        return None
    return festcal._dnode(ast, v)[0]


def limit_steps(ex, v='x', tgt='0', direc=None, am='rad'):
    s, ts = _norm(ex).strip(), _norm(str(tgt)).strip()
    prob = 'limit(%s, %s, %s)' % (s, v, ts) if not direc else 'limit(%s, %s, %s, %s)' % (s, v, ts, direc)
    steps = []
    _cv_cache = [False, None]

    def get_cv():
        if not _cv_cache[0]:
            _cv_cache[0] = True
            _cv_cache[1] = _ceval(prob, am)
        return _cv_cache[1]

    if ts.lower() in ('oo', '+oo', 'inf', '+inf', '-oo', '-inf'):
        sg = -1.0 if ts.startswith('-') else 1.0
        sp = _split(s, '/')
        if len(sp) == 2:
            Np, Dp = _ppoly(sp[0]), _ppoly(sp[1])
            if Np is not None and Dp is not None and len(set(Np.vars()) | set(Dp.vars())) <= 1:
                dn, dd = Np.tdeg(), Dp.tdeg()
                steps.append(_st('Divide by highest power', 'Divide top & bottom by %s^%d' % (v, max(dn, dd)), prob, 'deg %d vs %d' % (dn, dd)))
                if dn < dd:
                    ans = '0'
                elif dn == dd:
                    ans = _qstr(_qd(Np.lc(), Dp.lc()))
                else:
                    lc = _qd(Np.lc(), Dp.lc())
                    ans = 'oo' if ((1 if lc[0] > 0 else -1) * (1 if (sg > 0 or (dn - dd) % 2 == 0) else -1)) > 0 else '-oo'
                steps.append(_st('Evaluate limit at infinity', 'Lower-order terms -> 0', None, ans))
                return _ok('Limit at Infinity', prob, ans, steps, ['Leading Terms'])
        cv = get_cv()
        if len(sp) == 2 and cv:
            dn_s = _deriv_one(sp[0], v) or _ceval('diff(%s, %s)' % (sp[0], v)) or sp[0]
            dd_s = _deriv_one(sp[1], v) or _ceval('diff(%s, %s)' % (sp[1], v)) or sp[1]
            steps.append(_st("L'Hopital's rule", 'oo/oo: differentiate top & bottom', prob, 'limit((%s)/(%s), %s, %s)' % (dn_s, dd_s, v, ts)))
            steps.append(_st('Evaluate limit', 'Simplify limit', None, cv))
            return _ok('Limit at Infinity', prob, cv, steps, ["L'Hopital's Rule"])
        return _ok('Limit at Infinity', prob, cv, [_st('Evaluate limit', 'Asymptotic behavior', prob, cv)], ['Asymptotics']) if cv else _no('Limit', prob)

    av = _eval_num_str(ts, am=am)
    if av is None:
        return _no('Limit', prob)
    dir_v = _eval_num_str(s, {v: av}, am)
    if dir_v is not None:
        l1, r1 = _eval_num_str(s, {v: av - 1e-6}, am), _eval_num_str(s, {v: av + 1e-6}, am)
        if (l1 is None or abs(l1 - dir_v) < 1e-2 * (1 + abs(dir_v))) and (r1 is None or abs(r1 - dir_v) < 1e-2 * (1 + abs(dir_v))):
            cv = get_cv() if (_ppoly(s) is None and any(k in s for k in ('/', 'sqrt(', 'sin(', 'cos(', 'tan(', 'ln('))) else None
            ans = cv if (cv and 'limit(' not in cv) else _fnum(dir_v)
            return _ok('Limit', prob, ans, [_st('Direct substitution', 'Continuous at %s = %s' % (v, ts), prob, ans)], ['Direct Substitution'])

    sp = _split(s, '/')
    if len(sp) == 2:
        ns, ds = _unpar(sp[0]), _unpar(sp[1])
        nv, dv = _eval_num_str(ns, {v: av}, am), _eval_num_str(ds, {v: av}, am)
        if nv is not None and dv is not None and abs(nv) < 1e-7 and abs(dv) < 1e-7:
            Np, Dp = _ppoly(ns), _ppoly(ds)
            if Np is not None and Dp is not None:
                nf, df = _fs.factor_steps(ns), _fs.factor_steps(ds)
                steps.append(_st('Check form', 'Direct substitution gives 0/0', prob, '0/0'))
                steps.append(_st('Factor and cancel', 'Cancel common factor (%s - %s)' % (v, ts), s, '(%s)/(%s)' % (nf['answer_str'] or ns, df['answer_str'] or ds)))
                cv = get_cv()
                vn = _eval_num_str(s, {v: av + 1e-6}, am)
                ans = cv if (cv and 'limit(' not in cv) else _fnum(vn)
                steps.append(_st('Direct substitution', 'Substitute %s = %s' % (v, ts), None, ans))
                return _ok('Limit (Factor & Cancel)', prob, ans, steps, ['Factor and Cancel'])
            if 'sqrt(' in ns and ('-' in ns or '+' in ns):
                conj = ns.replace('-', '+') if '-' in ns else ns.replace('+', '-')
                steps.append(_st('Check form', '0/0 indeterminate form', prob, '0/0'))
                steps.append(_st('Multiply by conjugate', 'Multiply top & bottom by (%s)' % conj, s, '((%s)*(%s))/((%s)*(%s))' % (ns, conj, ds, conj)))
                cv = get_cv()
                ans = cv if (cv and 'limit(' not in cv) else _fnum(_eval_num_str(s, {v: av + 1e-6}, am))
                steps.append(_st('Cancel & substitute', 'Evaluate at %s = %s' % (v, ts), None, ans))
                return _ok('Limit (Conjugate)', prob, ans, steps, ['Conjugate'])
            steps.append(_st('Check form', '0/0 indeterminate form', prob, '0/0'))
            cn, cd = ns, ds
            for _ in range(3):
                dn_s, dd_s = _deriv_one(cn, v), _deriv_one(cd, v)
                if dn_s is None or dd_s is None:
                    break
                steps.append(_st("L'Hopital's rule", 'Differentiate top & bottom', 'limit((%s)/(%s), %s, %s)' % (cn, cd, v, ts), 'limit((%s)/(%s), %s, %s)' % (dn_s, dd_s, v, ts)))
                vn2, vd2 = _eval_num_str(dn_s, {v: av}, am), _eval_num_str(dd_s, {v: av}, am)
                if vn2 is not None and vd2 is not None and abs(vd2) > 1e-8:
                    cv = get_cv()
                    ans = cv if (cv and 'limit(' not in cv) else _fnum(vn2 / vd2)
                    steps.append(_st('Direct substitution', 'Substitute %s = %s' % (v, ts), None, ans))
                    return _ok("Limit (L'Hopital's Rule)", prob, ans, steps, ["L'Hopital's Rule"])
                cn, cd = dn_s, dd_s
        if dv is not None and abs(dv) < 1e-7 and (nv is None or abs(nv) > 1e-6):
            vl, vr = _eval_num_str(s, {v: av - 1e-5}, am), _eval_num_str(s, {v: av + 1e-5}, am)
            ls, rs = ('oo' if (vl and vl > 0) else '-oo'), ('oo' if (vr and vr > 0) else '-oo')
            if direc in ('-', -1, '-1'):
                return _ok('One-Sided Limit', prob, ls, [_st('Left-hand limit', 'c/0 pole', prob, ls)], ['One-Sided Check'])
            if direc in ('+', 1, '+1', '1'):
                return _ok('One-Sided Limit', prob, rs, [_st('Right-hand limit', 'c/0 pole', prob, rs)], ['One-Sided Check'])
            steps.append(_st('Check one-sided limits', 'Evaluate left & right at pole', prob, 'left=%s, right=%s' % (ls, rs)))
            ans = ls if ls == rs else 'does not exist'
            steps.append(_st('One-sided conclusion', 'Both sides agree' if ls == rs else 'Left != right limit', None, ans))
            return _ok('Limit', prob, ans, steps, ['One-Sided Check'])

    vl, vr = _eval_num_str(s, {v: av - 1e-5}, am), _eval_num_str(s, {v: av + 1e-5}, am)
    if vl is not None and vr is not None:
        if abs(vl - vr) > 1e-3 * (1 + abs(vl) + abs(vr)):
            return _ok('Limit (DNE)', prob, 'does not exist', [_st('One-sided limits differ', 'left=%s, right=%s' % (_fnum(vl), _fnum(vr)), prob, 'does not exist')], ['One-Sided Check'])
        cv = get_cv()
        ans = cv if (cv and 'limit(' not in cv) else _fnum(0.5 * (vl + vr))
        return _ok('Limit', prob, ans, [_st('Evaluate limit', 'Approach %s = %s' % (v, ts), prob, ans)], ['Limit'])
    return _no('Limit', prob)


def _fb_sum(ts, v, lo, hi):
    prob = 'sum(%s, %s, %s, %s)' % (ts, v, lo, hi)
    st_i = int(round(float(lo)))
    if hi.strip().lower() not in ('oo', 'inf', '+oo', 'infinity'):
        tot = 0.0
        for k in range(st_i, int(round(float(hi))) + 1):
            vk = _eval_num_str(ts, {v: k})
            if vk is None:
                return _no('Sum', prob)
            tot += vk
        ans = _fnum(tot)
        return _ok('Finite Sum', prob, ans, [_st('Direct summation', 'Add terms', prob, ans)], ['Direct Summation'])
    rvs = []
    for k in range(max(st_i, 1), max(st_i, 1) + 4):
        a0, a1 = _eval_num_str(ts, {v: k}), _eval_num_str(ts, {v: k + 1})
        if a0 is None or a1 is None or abs(a0) < 1e-12:
            rvs = []
            break
        rvs.append(a1 / a0)
    if len(rvs) == 4 and all(abs(r - rvs[0]) < 1e-7 for r in rvs[1:]):
        r = rvs[0]
        if abs(r) < 1.0:
            ans = _fnum(_eval_num_str(ts, {v: st_i}) / (1.0 - r))
            return _ok('Geometric Series', prob, ans, [_st('Common ratio', 'r = ' + _fnum(r), prob, 'r = ' + _fnum(r)), _st('Geometric sum', '|r| < 1 => a_0/(1-r)', None, ans)], ['Geometric Series'])
        return _ok('Geometric Series', prob, 'diverges', [_st('Common ratio', '|r| >= 1 => diverges', prob, 'diverges')], ['Geometric Series'])
    sc = ts.replace(' ', '')
    if sc in ('1/(%s*(%s+1))' % (v, v), '1/(%s^2+%s)' % (v, v)):
        ans = _fnum(1.0 / st_i)
        return _ok('Telescoping Series', prob, ans, [_st('Partial fractions', '1/%s - 1/(%s+1)' % (v, v), ts, '1/%s - 1/(%s+1)' % (v, v)), _st('Telescoping sum', 'Middle terms cancel', None, ans)], ['Telescoping'])
    if sc == '1/%s^2' % v and st_i == 1:
        return _ok('p-Series', prob, 'pi^2/6', [_st('p-Series Test', 'p = 2 > 1 converges', prob, 'p = 2 > 1'), _st('Basel sum', 'Exact Euler value', prob, 'pi^2/6')], ['p-Series'])
    vb = _eval_num_str(ts, {v: 500})
    if vb is not None and abs(vb) > 1e-3:
        return _ok('Test for Divergence', prob, 'diverges', [_st('Test for Divergence', 'Terms do not go to 0', 'lim(%s, %s, oo)' % (ts, v), 'diverges')], ['Divergence Test'])
    return _no('Series', prob)


def _fb_taylor(ex, v='x', ctr='0', ord_s='4', am='rad'):
    a = _eval_num_str(ctr, am=am)
    if a is None:
        return _no('Taylor Polynomial', ex)
    no = max(1, min(6, int(float(ord_s))))
    prob = 'taylor(%s, %s, %s, %d)' % (ex, v, ctr, no)
    cur, st, terms, fact = ex, [], [], 1
    dx = v if abs(a) < 1e-11 else '(%s - %s)' % (v, ctr)
    for k in range(no + 1):
        if k > 0:
            fact *= k
            cur = _deriv_one(cur, v)
            if cur is None:
                return _no('Taylor Polynomial', prob)
            st.append(_st('Derivative #%d' % k, 'Differentiate wrt ' + v, None, 'f^(%d)(%s) = %s' % (k, v, cur)))
        vk = _eval_num_str(cur, {v: a}, am)
        if vk is None:
            return _no('Taylor Polynomial', prob)
        ck = vk / fact
        if abs(ck) > 1e-10:
            neg, ac = ck < 0, _fnum(abs(ck))
            tm = ac if k == 0 else (dx if (k == 1 and ac == '1') else ('%s*%s' % (ac, dx) if k == 1 else ('%s^%d' % (dx, k) if ac == '1' else '%s*%s^%d' % (ac, dx, k))))
            terms.append((('-' + tm) if neg else tm) if not terms else ((' - ' + tm) if neg else (' + ' + tm)))
    ans = (''.join(terms) if terms else '0') + ' + O(%s^%d)' % (dx, no + 1)
    st.append(_st('Taylor polynomial', 'Assemble f^(k)(a)/k!*(%s)^k' % dx, None, ans))
    return _ok('Taylor Polynomial', prob, ans, st, ['Taylor Formula'])
