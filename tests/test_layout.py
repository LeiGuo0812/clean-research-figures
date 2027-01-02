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
SCRIPTS = Path(os.environ.get("CLEANFIG_MODULE", ROOT/"skills"/"clean-research-figures"/"scripts"))
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS.parent)]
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

    def _grid(self, *, dpi=100, height_pt=288, cols=2):
        fig = plt.figure(figsize=(6, height_pt/72), dpi=dpi)
        for y in (.59, .10):
            for i in range(cols):
                ax = fig.add_axes([(i+.10)/cols, y, .76/cols, .29])
                ax.set_axis_off()
        return fig

    def test_same_size_reflow_is_opt_in_for_hand_drawn_panels(self):
        fig = self._grid(cols=3)
        before = [ax.get_position().bounds for ax in fig.axes]
        self.assertFalse(cf.auto_layout(fig)['actions'])
        np.testing.assert_allclose(before, [ax.get_position().bounds for ax in fig.axes])
        width_mm = fig.get_figwidth() * 25.4
        report = cf.auto_layout(fig, reflow=True, grow=True)
        self.assertTrue(report['ok'])
        a, b, _, d, _, _ = [ax.bbox for ax in fig.axes]
        np.testing.assert_allclose(np.array([b.x0-a.x1, a.y0-d.y1])*72/fig.dpi,
                                   6*width_mm/183, atol=1e-6)
        self.assertAlmostEqual(fig.get_figwidth()*25.4, width_mm)
        self.assertAlmostEqual(a.x0 * 72/fig.dpi, 5)

    def test_explicit_reflow_respects_existing_row_plan_and_check_mode(self):
        fig = self._grid()
        cf.auto_layout(fig, row_ratios=((2, 1), (1, 2)), grow=True)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'custom'
            with self.assertRaises(ValueError):
                cf.export(fig, path, 'Illustrative data.', layout='check', reflow=True)
            self.assertFalse(list(path.parent.iterdir()))
            cf.export(fig, path, 'Illustrative data.', reflow=True, grow=True, dpi=100)
            self.assertTrue(path.with_suffix('.pdf').is_file())
        a, b, c, d = [ax.bbox for ax in fig.axes]
        self.assertAlmostEqual(a.width / b.width, 2, places=4)
        self.assertAlmostEqual(d.width / c.width, 2, places=4)

    def test_reflow_refuses_to_split_unrecognized_overlaid_axes(self):
        fig, ax = plt.subplots()
        ax.plot([0, 1], [1, 2])
        ax.twinx().plot([0, 1], [5, 3])
        before = [a.get_position().bounds for a in fig.axes]
        report = cf.auto_layout(fig, reflow=True, grow=True, strict=False)
        self.assertFalse(report['ok'])
        self.assertTrue(report['rolled_back'])
        np.testing.assert_allclose(before, [a.get_position().bounds for a in fig.axes])

    def test_gaps_scale_with_print_width_in_both_directions(self):
        # Measure rendered edges, not just the value in the action log.
        for width, dpi, expected in [(70, 100, 3), (85, 72, 3),
                                     (85, 300, 3), (120, 96, 6*120/183),
                                     (183, 100, 6), (240, 144, 6*240/183), (310, 96, 9)]:
            with self.subTest(width=width, dpi=dpi):
                fig = self._grid(dpi=dpi)
                report = cf.auto_layout(fig, width_mm=width, grow=True)
                step = next(a for a in report['actions'] if a['kind'] == 'reflow')
                self.assertAlmostEqual(step['gutter_pt'], expected, places=3)
                a, b, c, _ = (ax.bbox for ax in fig.axes)
                np.testing.assert_allclose([(b.x0-a.x1)*72/dpi, (a.y0-c.y1)*72/dpi],
                                           expected, atol=1e-6)
                self.assertAlmostEqual(a.x0*72/dpi, 5)
                before = [ax.get_position().bounds for ax in fig.axes]
                again = cf.auto_layout(fig, width_mm=width, grow=True)
                self.assertFalse(again['actions'])
                np.testing.assert_allclose(before, [ax.get_position().bounds for ax in fig.axes])
                plt.close(fig)

    def test_smaller_spacing_keeps_narrow_row_breaks(self):
        # Two 74 pt panels fit with 3 pt between them but not with the original
        # 9 pt planning allowance. Keep all four panels stacked.
        fig = self._grid()
        cf.auto_layout(fig, width_mm=164*25.4/72, grow=True)
        axes = [ax.bbox for ax in fig.axes]
        for prev, nxt in zip(axes, axes[1:]):
            self.assertAlmostEqual(prev.x0, nxt.x0)
            self.assertAlmostEqual((prev.y0-nxt.y1)*72/fig.dpi, 3)

    def test_wide_layout_keeps_space_for_panels_and_respects_fixed_height(self):
        # Ten 74 pt panels leave 81 pt for nine gaps, at the upper limit.
        fig = self._grid(cols=10)
        r = cf.auto_layout(fig, width_mm=831*25.4/72, grow=True)
        self.assertAlmostEqual(r['actions'][-1]['gutter_pt'], 9)
        self.assertAlmostEqual(fig.axes[0].bbox.width*72/fig.dpi, 74)
        # Two 58 pt rows and two 5 pt margins fit exactly at the fallback gap.
        fig = self._grid(height_pt=132)
        r = cf.auto_layout(fig, width_mm=240, grow=False)
        self.assertEqual(r['actions'][-1]['gutter_pt'], 6)
        self.assertAlmostEqual(fig.get_figheight()*72, 132)
        a, b, c, _ = (ax.bbox for ax in fig.axes)
        np.testing.assert_allclose([(b.x0-a.x1)*72/fig.dpi, (a.y0-c.y1)*72/fig.dpi], 6)

    def test_panel_letter_stays_outside_an_image_at_the_left_edge(self):
        fig = plt.figure(figsize=(6, 2))
        for tag, x in zip("AB", [.01, .51]):
            cf.panel(fig, tag, x, .98)
            ax = fig.add_axes([x, .1, .45, .8])
            ax.imshow([[1, 0], [0, 1]], aspect="auto")
            ax.set_axis_off()
        cf.auto_layout(fig, width_mm=120, grow=True)
        for tag, ax in zip(fig.texts, fig.axes):
            self.assertGreater((tag.get_window_extent().y0-ax.bbox.y1)*72/fig.dpi, 1)

    def test_exact_row_ratios_on_data_axes_with_colorbar_and_side_columns(self):
        from templates import mixed
        rows = ((1, 1, 1, 1), (1, 1), (3, 1))
        fig, caption = mixed.demo()
        cf.auto_layout(fig)
        ticks = fig.axes[4].get_yticks()
        fig.set_figheight(190/25.4)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'mixed'
            cf.export(fig, path, caption, dpi=100, width_mm=183, row_ratios=rows, grow=True)
            self.assertTrue(path.with_suffix('.svg').exists())
            for w in (183, 240):
                result = cf.auto_layout(fig, width_mm=w, grow=True)
                self.assertTrue(result['ok'])
                panels = [a for a in fig.axes if not hasattr(a, '_colorbar')]
                self.assertEqual(len(panels), 8)
                self.assertEqual([t.get_text() for t in fig.texts], list("ABCDEFGH"))
                for axes, expected in zip((panels[:4], panels[4:6], panels[6:]), rows):
                    np.testing.assert_allclose([a.bbox.width/axes[-1].bbox.width for a in axes],
                                               expected, atol=1e-4)
                    np.testing.assert_allclose([a.bbox.y1 for a in axes], axes[0].bbox.y1)
                np.testing.assert_allclose(panels[4].get_yticks(), ticks)
                self.assertEqual(len(panels[3].texts), 8)
                self.assertEqual(len(panels[2].get_legend().get_texts()), 2)

    def test_impossible_requested_rows_restore_geometry(self):
        fig = self._grid()
        for bad in ((), ((1, 2),), ((1, 0), (3, 1)), ((-1, 1), (3, 1)),
                    ((1, np.nan), (3, 1)), (1, 1, 1, 1)):
            with self.assertRaises(ValueError):
                cf.auto_layout(fig, row_ratios=bad)
        original = [a.get_position().bounds for a in fig.axes]
        result = cf.auto_layout(fig, width_mm=32, grow=True,
                                row_ratios=((1, 1, 1, 1),), strict=False)
        self.assertTrue(result["rolled_back"])
        np.testing.assert_allclose(original, [a.get_position().bounds for a in fig.axes])
        self.assertFalse(hasattr(fig, "_cleanfig_rows"))

    def test_no_invalid_constraints(self):
        fig = plt.figure()
        for bad in [-1, 0, float('nan'), float('inf')]:
            with self.assertRaises(ValueError):
                cf.auto_layout(fig, min_pt=bad)
            with self.assertRaises(ValueError):
                cf.layout_report(fig,width_mm=bad)
