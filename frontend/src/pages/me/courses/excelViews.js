// nm7 Courses, Excel for data analysts: extra pictures a scene snapshot can carry beside the grid (snapshot.views:
// [{ kind, ... }]), drawn under the sheet by ExcelScene.jsx. E1 has none; E3 adds its pivot table and chart views here,
// one line each (XL_VIEWS.pivot = PivotView), with their recorder actions in lib/excel (registerAction).
import ExcelListView from './ExcelListView';
import { ChartView, GoalView, KpiView, PivotView, SparkView } from './ExcelViews';

export const XL_VIEWS = {};
XL_VIEWS.list = ExcelListView; // E2: the drop-down list (Data validation)
// E3: chapters 9 to 11 (lib/excel/scenes.js records them)
XL_VIEWS.pivot = PivotView;
XL_VIEWS.chart = ChartView;
XL_VIEWS.spark = SparkView;
XL_VIEWS.kpi = KpiView;
XL_VIEWS.goal = GoalView;
