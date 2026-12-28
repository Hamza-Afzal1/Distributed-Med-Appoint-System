import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { COLORS, HOSPITALS, STATUS_STYLES } from '../theme';

export function HospitalGroupedBarChart({ data = [] }) {
  if (!data.length) return <Text style={styles.empty}>No hospital data</Text>;
  const maxVal = Math.max(...data.map((d) => d.total || 0), 4);
  const BAR_H = 135;
  const series = [
    { key: 'total', label: 'Total', color: COLORS.primary },
    { key: 'active', label: 'Active', color: COLORS.emerald },
    { key: 'completed', label: 'Completed', color: '#475569' },
    { key: 'cross_hospital', label: 'Cross-Hosp', color: '#F59E0B' },
  ];

  return (
    <View>
      <View style={styles.legendRow}>
        {series.map((s) => (
          <View key={s.key} style={styles.legendItem}>
            <View style={[styles.legendDot, { backgroundColor: s.color }]} />
            <Text style={styles.legendText}>{s.label}</Text>
          </View>
        ))}
      </View>

      <View style={[styles.groupArea, { height: BAR_H + 54 }]}>
        {data.map((item) => {
          const hColor = HOSPITALS[item.code]?.color || COLORS.primary;
          return (
            <View key={item.code} style={styles.groupCol}>
              <View style={[styles.barsWrap, { height: BAR_H }]}>
                {series.map((s) => {
                  const val = Number(item[s.key] || 0);
                  const pct = Math.max((val / maxVal) * 100, val > 0 ? 8 : 3);
                  return (
                    <View key={s.key} style={styles.barSlot}>
                      <Text style={styles.barVal}>{val}</Text>
                      <View
                        style={[
                          styles.bar,
                          {
                            height: `${pct}%`,
                            backgroundColor: val > 0 ? s.color : '#E2E8F0',
                          },
                        ]}
                      />
                    </View>
                  );
                })}
              </View>
              <Text style={[styles.groupTitle, { color: hColor }]} numberOfLines={1}>{item.name}</Text>
              <Text style={styles.groupSub}>Node {item.code}</Text>
            </View>
          );
        })}
      </View>
    </View>
  );
}

export function StatusStackedChart({ byStatus = {} }) {
  const entries = Object.entries(byStatus).filter(([, v]) => Number(v) > 0);
  const total = entries.reduce((sum, [, v]) => sum + Number(v), 0);
  if (total === 0) return <Text style={styles.empty}>No appointment status data</Text>;

  const sorted = entries.sort((a, b) => Number(b[1]) - Number(a[1]));

  return (
    <View>
      <View style={styles.statusHeroRow}>
        <Text style={styles.statusTotal}>{total}</Text>
        <Text style={styles.statusTotalLabel}>total appointments across 3 hospital DBs</Text>
      </View>

      <View style={styles.stackedTrack}>
        {sorted.map(([status, count]) => {
          const style = STATUS_STYLES[status] || { dot: COLORS.primary };
          const pct = (Number(count) / total) * 100;
          return (
            <View
              key={status}
              style={{ width: `${pct}%`, height: '100%', backgroundColor: style.dot }}
            />
          );
        })}
      </View>

      <View style={styles.statusList}>
        {sorted.map(([status, count]) => {
          const s = STATUS_STYLES[status] || { fg: COLORS.text, bg: '#F1F5F9', dot: COLORS.primary };
          const pct = Math.round((Number(count) / total) * 100);
          return (
            <View key={status} style={styles.statusRow}>
              <View style={styles.statusRowLeft}>
                <View style={[styles.statusColorDot, { backgroundColor: s.dot }]} />
                <Text style={styles.statusName}>{status}</Text>
              </View>
              <View style={[styles.statusCountPill, { backgroundColor: s.bg }]}>
                <Text style={[styles.statusCountText, { color: s.fg }]}>{count}  ({pct}%)</Text>
              </View>
            </View>
          );
        })}
      </View>
    </View>
  );
}

export function TrendBarChart({ data = [] }) {
  if (!data.length) return <Text style={styles.empty}>No trend data</Text>;
  const maxVal = Math.max(...data.map((d) => Number(d.count || 0)), 4);
  const H = 128;

  return (
    <View style={[styles.trendRow, { height: H + 48 }]}>
      {data.map((d) => {
        const count = Number(d.count || 0);
        const hPct = Math.max((count / maxVal) * 100, count > 0 ? 12 : 4);
        const isToday = Boolean(d.is_today);
        return (
          <View key={d.date} style={styles.trendCol}>
            <View style={[styles.trendBarWrap, { height: H }]}>
              <Text style={[styles.trendVal, isToday && { color: COLORS.emerald }]}>{count}</Text>
              <View
                style={[
                  styles.trendBar,
                  {
                    height: `${hPct}%`,
                    backgroundColor: isToday ? COLORS.emerald : '#38BDF8',
                  },
                ]}
              />
            </View>
            <View style={[styles.trendLabelPill, isToday && { backgroundColor: COLORS.emeraldLight }]}>
              <Text style={[styles.trendLabel, isToday && { color: COLORS.emerald, fontWeight: '800' }]}>
                {isToday ? 'Today' : d.label}
              </Text>
            </View>
          </View>
        );
      })}
    </View>
  );
}

export function DepartmentProgressChart({ items = [] }) {
  if (!items.length) return <Text style={styles.empty}>No department data</Text>;
  const maxVal = Math.max(...items.map((d) => Number(d.count || 0)), 1);
  const colors = [COLORS.primary, COLORS.emerald, COLORS.violet, '#4F46E5', '#F59E0B', '#EC4899'];

  return (
    <View style={{ gap: 11, marginTop: 4 }}>
      {items.slice(0, 6).map((item, idx) => {
        const pct = Math.max((Number(item.count || 0) / maxVal) * 100, 6);
        return (
          <View key={item.department} style={styles.deptRow}>
            <View style={styles.deptTop}>
              <Text style={styles.deptName}>{item.department}</Text>
              <Text style={styles.deptCount}>{item.count} visits</Text>
            </View>
            <View style={styles.deptTrack}>
              <View style={[styles.deptFill, { width: `${pct}%`, backgroundColor: colors[idx % colors.length] }]} />
            </View>
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  empty: { color: COLORS.textMuted, fontSize: 13, paddingVertical: 20, textAlign: 'center' },
  legendRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 14, marginBottom: 12 },
  legendItem: { flexDirection: 'row', alignItems: 'center' },
  legendDot: { width: 9, height: 9, borderRadius: 5, marginRight: 6 },
  legendText: { fontSize: 11.5, color: COLORS.textSecondary, fontWeight: '600' },

  groupArea: { flexDirection: 'row', alignItems: 'flex-end', justifyContent: 'space-around', gap: 10 },
  groupCol: { flex: 1, alignItems: 'center' },
  barsWrap: { flexDirection: 'row', alignItems: 'flex-end', justifyContent: 'center', gap: 6, width: '100%', paddingHorizontal: 4, borderBottomWidth: 1, borderBottomColor: COLORS.border },
  barSlot: { flex: 1, maxWidth: 26, height: '100%', justifyContent: 'flex-end', alignItems: 'center' },
  barVal: { fontSize: 10, fontWeight: '700', color: COLORS.textSecondary, marginBottom: 3 },
  bar: { width: '100%', borderTopLeftRadius: 6, borderTopRightRadius: 6, minHeight: 3 },
  groupTitle: { fontSize: 12.5, fontWeight: '800', marginTop: 8 },
  groupSub: { fontSize: 10.5, color: COLORS.textMuted, marginTop: 1 },

  statusHeroRow: { flexDirection: 'row', alignItems: 'baseline', gap: 8, marginBottom: 10 },
  statusTotal: { fontSize: 28, fontWeight: '800', color: COLORS.text },
  statusTotalLabel: { fontSize: 12, color: COLORS.textMuted, flex: 1 },
  stackedTrack: { flexDirection: 'row', height: 14, borderRadius: 7, overflow: 'hidden', backgroundColor: '#F1F5F9', marginBottom: 14 },
  statusList: { gap: 8 },
  statusRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  statusRowLeft: { flexDirection: 'row', alignItems: 'center' },
  statusColorDot: { width: 10, height: 10, borderRadius: 5, marginRight: 8 },
  statusName: { fontSize: 12.5, fontWeight: '600', color: COLORS.text },
  statusCountPill: { paddingHorizontal: 9, paddingVertical: 3, borderRadius: 999 },
  statusCountText: { fontSize: 11, fontWeight: '700' },

  trendRow: { flexDirection: 'row', alignItems: 'flex-end', justifyContent: 'space-between', gap: 6 },
  trendCol: { flex: 1, alignItems: 'center' },
  trendBarWrap: { width: '100%', maxWidth: 34, justifyContent: 'flex-end', alignItems: 'center', borderBottomWidth: 1, borderBottomColor: COLORS.border },
  trendVal: { fontSize: 10.5, fontWeight: '700', color: COLORS.textSecondary, marginBottom: 4 },
  trendBar: { width: '100%', borderTopLeftRadius: 8, borderTopRightRadius: 8, minHeight: 4 },
  trendLabelPill: { marginTop: 7, paddingHorizontal: 6, paddingVertical: 2, borderRadius: 6 },
  trendLabel: { fontSize: 10, color: COLORS.textMuted, fontWeight: '600' },

  deptRow: { gap: 5 },
  deptTop: { flexDirection: 'row', justifyContent: 'space-between' },
  deptName: { fontSize: 12.5, fontWeight: '700', color: COLORS.text },
  deptCount: { fontSize: 11.5, fontWeight: '700', color: COLORS.textSecondary },
  deptTrack: { height: 9, borderRadius: 5, backgroundColor: '#EEF2F7', overflow: 'hidden' },
  deptFill: { height: '100%', borderRadius: 5 },
});
