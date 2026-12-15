"""Publish the reviewed figure selection, keeping the acquisition inventory intact."""
from collections import Counter

# Source-specific editorial decisions, not predictions or ground truth.
UNPAIRED = {
    'R097-F03': '扩展视野重建对照，含局部放大框',
    'R100-F01': '体模与患者重建并排，含测量标记',
    'R128-F02': '腹部 CT 与分割结果并排，含彩色覆盖层',
}
FOCUS = {
    'R008-F04': '牙科条纹与活动舌可见性',
    'R008-F05': '牙科条纹与扁桃体可见性',
    'R008-F06': '口底条纹与同部位对照',
    'R009-F03': '牙科、髋部和支架分别按面板观察',
    'R020-F01': '上排运动示例，下排为论文指定的对照',
    'R037-F04': '舌根与颈椎的干扰范围',
    'R037-F05': '运动样干扰与局部对照',
    'R059-F03': '对比校正前后骨性连接的显示',
    'R059-F04': '核对校正引入的缺损样表现',
    'R059-F05': '白区伪影与未校正重建对照',
    'R059-F06': '钛笼后方的白区伪影',
    'R061-F04': '髋关节置换术后的低密度伪影',
    'R088-F04': '冠脉曲面重建的阶梯样错位',
}
REF = {'V003':'V001','V004':'V002','V007':'V005','V008':'V006'}

def selection(figures, pairs, scope):
    """Edit metadata only. Never unlink or overwrite an original image."""
    by_id = {p['id']:p for p in pairs}
    for f in figures:
        key = f['id']
        if not f.get('archive_path'):
            continue
        if f['pairids']:
            if key in FOCUS:
                assert f.get('path') and f['modality_scope']=='CT 示例'
                f['collection']='伪影与对照'
            elif f.get('path'):
                f['collection']='其他 CT' if f['modality_scope']=='CT 示例' and key!='R072-F02' else '辅助资料'
        elif key in UNPAIRED:
            assert f.get('path')
            f.update(collection='影像待配文',use=UNPAIRED[key]+'。需先分离面板，待复核。')
        else:
            f.update(collection='归档索引',path=None,availability='仅本地有图',
                     evid='仅存索引',use='仅供文献追溯，不作为独立影像样本。',
                     why='已从影像集合排除。可按原文图号回查。')
    public=Counter(f['source'] for f in figures if f.get('path'))
    archived=Counter(f['source'] for f in figures if f.get('collection')=='归档索引')
    for s in scope:
        s['public']=public[s['s']]
        s['local_only']=s['archive_local']-s['public']
        if archived[s['s']]:
            s['notes']=f"已取得 {s['archive_local']} 幅，仓库保留 {s['public']} 幅。{archived[s['s']]} 幅只留归档索引。"
    focus=[]
    for p in pairs:
        if p['figure'] not in FOCUS:
            continue
        assert p['file'] and not p['training_eligible']
        ref=by_id.get(REF.get(p['id']))
        if ref:
            assert ref['file'] and ref['figure']==p['figure']
        focus.append(dict(p,review_target=FOCUS[p['figure']],reference_id=ref['id'] if ref else None,
                          input_files=[ref['file'],p['file']] if ref else [p['file']]))
    assert len(focus)==25 and {p['figure']for p in focus}==set(FOCUS)
    return focus

def refresh():
    from build import BANK,lines,rows
    root=BANK/'audit'
    figs,pairs,scope=[lines(root/(name+'.jsonl')) for name in ('figures','pairs','scope')]
    focus=selection(figs,pairs,scope)
    for key,records in [('figures',figs),('scope',scope),('ct_focus',focus)]:
        rows(root/(key+'.jsonl'),records)
    print(Counter(f.get('collection') for f in figs if f.get('path')))

if __name__=='__main__':
    refresh()
