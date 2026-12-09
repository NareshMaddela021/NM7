// nm7 Courses, Excel for data analysts: extra pictures a scene snapshot can carry beside the grid (snapshot.views:
// [{ kind, ... }]), drawn under the sheet by ExcelScene.jsx. E1 has none; E3 adds its pivot table and chart views here,
// one line each (XL_VIEWS.pivot = PivotView), with their recorder actions in lib/excel (registerAction).
import ExcelListView from './ExcelListView';

export const XL_VIEWS = {};
XL_VIEWS.list = ExcelListView; // E2: the drop-down list (Data validation)
