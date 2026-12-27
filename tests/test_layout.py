"""Rendering and rollback tests for final-size composition."""
from pathlib import Path
import os
import sys
import tempfile
import unittest
from collections import Counter
from xml.etree import ElementTree as ET
import numpy as np
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(os.environ.get("CLEANFIG_MODULE", ROOT/"skills"/"clean-research-figures"/"scripts")))
import cleanfig as cf


class LayoutTests(unittest.TestCase):
    def setUp(self):
        ctx = mpl.rc_context()
        ctx.__enter__()
        self.addCleanup(ctx.__exit__, None, None, None)
        self.addCleanup(plt.close, 'all')
        cf.style()

    def test_fixed_size_diagnostic_and_failed_export_leave_no_artifacts(self):
        fig = plt.figure(figsize=(2,2))
        label = fig.text(.96, .1, 'Effect [95% CI]', color='#FF69B4', alpha=.61)
        report = cf.layout_report(fig)
        self.assertFalse(report['ok'])
        self.assertEqual(report['issues'][0]['kind'], 'outside')
        with self.assertRaises(cf.LayoutError):
            cf.check(fig, strict=True)
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)/'plate'
            base.with_suffix('.md').write_text('old')
            with self.assertRaises(cf.LayoutError):
                cf.export(fig, base, "Caption", dpi=90)
            self.assertEqual([base.with_suffix('.md')], list(Path(folder).iterdir()))
            self.assertEqual(base.with_suffix('.md').read_text(), 'old')
        self.assertEqual(label.get_position(),(.96,.1))
        self.assertEqual(label.get_text(),'Effect [95% CI]')
        self.assertEqual(label.get_alpha(),.61)
        self.assertEqual(label.get_color(),'#FF69B4')

    def test_projected_floor_and_single_multiplier(self):
        fig = plt.figure(figsize=(180/25.4,2))
        key = cf.key_label(fig.text(.1,.6,'Region',fontsize=8))
        small = fig.text(.1,.3,'P = .01',fontsize=6,alpha=.28,color='#123456')
        check = cf.layout_report(fig, width_mm=90, min_pt=6)
        self.assertAlmostEqual(check['min_pt'],3)
        self.assertEqual(small.get_fontsize(),6)
        cf.auto_layout(fig, min_pt=7)
        cf.check(fig, strict=True)
        self.assertAlmostEqual(small.get_fontsize(),7)
        self.assertAlmostEqual(key.get_fontsize(),8.8)
        self.assertEqual((small.get_color(),small.get_alpha()),('#123456',.28))
        self.assertEqual(cf.auto_layout(fig,min_pt=7)['actions'],[])

    def test_strips_move_ticks_not_colors(self):
        fig,ax = plt.subplots(figsize=(4,3))
        ax.set_yticks([.25,.75],['VIS','LIM'])
        ax.tick_params(axis='y',length=0,pad=2)
        for j in range(2):
            ax.add_patch(Rectangle((-.04,j/2),.035,.5,fc='#073B4C',lw=0,
                                   transform=ax.transAxes,clip_on=False))
        before = [(p.get_bbox().bounds,p.get_facecolor()) for p in ax.patches]
        self.assertEqual(sum(x['kind']=='strip' for x in cf.layout_report(fig)['issues']),2)
        fit = cf.auto_layout(fig)
        self.assertTrue(fit['ok'])
        self.assertIn('tick-pad',[x['kind'] for x in fit['actions']])
        self.assertEqual([x.get_text() for x in ax.get_yticklabels()],['VIS','LIM'])
        self.assertEqual(before,[(p.get_bbox().bounds,p.get_facecolor()) for p in ax.patches])

    def test_clipping_is_not_silently_accepted(self):
        fig,ax = plt.subplots()
        ax.text(.99,.5,'P = .003',clip_on=True)
        self.assertIn('clipped',{x['kind'] for x in cf.layout_report(fig)['issues']})

    def test_opt_in_move_uses_display_space_and_protects_anchor(self):
        fig,ax = plt.subplots()
        ax.plot([0,1],[0,1])
        fixed = ax.text(.5,.5,'fixed',ha='center',va='center')
        t = cf.movable(ax.text(.5,.5,'move',ha='center',va='center'),direction='y',distance_pt=24)
        result = cf.auto_layout(fig)
        self.assertTrue(result['ok'])
        self.assertEqual(fixed.get_position(),(.5,.5))
        self.assertAlmostEqual(t.get_position()[0],.5)
        self.assertNotAlmostEqual(t.get_position()[1],.5)
        self.assertEqual(t.get_text(),'move')

    def test_reject_irreconcilable_labels(self):
        fig,ax = plt.subplots()
        for s in ('a = 0.283','b = 0.504'):
            ax.text(.5, .5, s)
        original = ax.get_position().bounds
        report=cf.auto_layout(fig,strict=False)
        self.assertTrue(report['rolled_back'])
        self.assertFalse(report['ok'])
        self.assertTrue(any(p['kind']=='overlap' for p in report['issues']))
        np.testing.assert_allclose(ax.get_position().bounds,original)

    def test_actual_reflow_fixed_width_preserves_inventory_and_limits(self):
        fig = plt.figure(figsize=(85/25.4, 2.1))
        for j in range(8):
            x,y = j%4/4, .98-(j//4)*.5
            cf.panel(fig,chr(65+j),x,y)
            a = fig.add_axes([x+.045,y-.38,.165,.28])
            a.plot([0,1],[j,j+1],color='#123456')
            a.set(xlabel='Time (s)',ylabel='Signal',xticks=[0,1],yticks=[j,j+1])
            a.text(.4,.9,'n = 48',transform=a.transAxes)
        bounds = [a.get_position().bounds for a in fig.axes]
        limits = [(a.get_xlim(),a.get_ylim()) for a in fig.axes]
        with self.assertRaises(cf.LayoutError):
            cf.auto_layout(fig)
        np.testing.assert_allclose(bounds,[a.get_position().bounds for a in fig.axes])
        result = cf.auto_layout(fig,grow=True,min_pt=7)
        self.assertTrue(result['ok'])
        self.assertAlmostEqual(fig.get_figwidth()*25.4,85)
        self.assertGreater(fig.get_figheight(),2.1)
        self.assertEqual(limits,[(a.get_xlim(),a.get_ylim()) for a in fig.axes])
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)/'figure'
            cf.export(fig,base,'Test',dpi=100)
            labels=Counter(''.join(t.itertext()).strip() for t in
                         ET.parse(base.with_suffix('.svg')).iter('{http://www.w3.org/2000/svg}text'))
            for s in ['n = 48','Signal','Time (s)']:
                self.assertEqual(labels[s],8)
            for s in 'ABCDEFGH':
                self.assertEqual(labels[s],1)

    def test_no_invalid_constraints(self):
        fig = plt.figure()
        for bad in [-1, 0, float('nan'), float('inf')]:
            with self.assertRaises(ValueError):
                cf.auto_layout(fig, min_pt=bad)
            with self.assertRaises(ValueError):
                cf.layout_report(fig,width_mm=bad)
