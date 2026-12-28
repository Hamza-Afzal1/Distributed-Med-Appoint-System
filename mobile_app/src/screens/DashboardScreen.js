import React from 'react';
import { ScrollView, StyleSheet, Text, TouchableOpacity, useWindowDimensions, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { COLORS, HOSPITALS, SHADOW, formatPKR } from '../theme';
import {
  ActionButton,
  Badge,
  Banner,
  Card,
  EmptyState,
  HospitalPill,
  KpiCard,
  LoadingState,
  StatusBadge,
} from '../components/UI';
import {
  DepartmentProgressChart,
  HospitalGroupedBarChart,
  StatusStackedChart,
  TrendBarChart,
} from '../components/Charts';

export default function DashboardScreen({
  data,
  loading,
  activeNode,
  onRefresh,
  onNavigate,
  onOpenBook,
  onInspectHospital,
  onLogout,
}) {
  const { width } = useWindowDimensions();
  const isWide = width >= 980;
  const activeHosp = HOSPITALS[activeNode] || HOSPITALS.H1;

  if (loading && !data) return <LoadingState text="Loading distributed hospital metrics..." />;
  if (!data) return <EmptyState icon="cloud-offline-outline" title="No dashboard data loaded" subtitle="Tap refresh to reconnect to the Python backend." />;

  const k = data.kpis || {};
  const cluster = data.cluster || {};
  const charts = data.charts || {};
  const warnings = data.warnings || [];
  const upcoming = data.upcoming_appointments || [];
  const activity = data.recent_activity || [];

  return (
    <ScrollView style={styles.scroll} contentContainerStyle={styles.container}>
      <View style={[styles.hero, SHADOW]}>
        <View style={[styles.heroAccent, { backgroundColor: activeHosp.color }]} />
        <View style={[styles.heroBody, !isWide && { flexDirection: 'column', alignItems: 'flex-start' }]}>
          <View style={{ flex: 1 }}>
            <View style={styles.heroPillRow}>
              <Badge label={`NODE ${activeHosp.code} ACTIVE`} fg="#FFFFFF" bg={activeHosp.color} dot="#FFFFFF" />
              <Badge
                label={`${k.online_nodes || 0}/${k.total_nodes || 3} Nodes Online`}
                fg={k.online_nodes === 3 ? '#6EE7B7' : '#FCD34D'}
                bg="rgba(255,255,255,0.12)"
                dot={k.online_nodes === 3 ? '#10B981' : '#F59E0B'}
              />
            </View>
            <Text style={styles.heroTitle}>{activeHosp.name}</Text>
            <Text style={styles.heroSub}>
              {activeHosp.city}  •  Connected live to Aziz Fatima, Faisal Hospital & Shaukat Khanum databases
            </Text>
          </View>
          <View style={styles.heroActions}>
            <ActionButton label="Book Appointment" icon="add-circle-outline" variant="primary" onPress={onOpenBook} />
            <ActionButton label="Other Hospitals" icon="swap-horizontal" variant="glass" onPress={() => onNavigate('network')} />
            <ActionButton icon="refresh" variant="glass" onPress={onRefresh} loading={loading} />
            {onLogout ? (
              <ActionButton label="Logout" icon="log-out-outline" variant="glass" onPress={onLogout} />
            ) : null}
          </View>
        </View>
      </View>

      {cluster.engine === 'sqlite' ? (
        <Banner
          kind="info"
          message="3-Node Local DB Mode active (hospital_aziz_fatima.db, hospital_faisal.db, hospital_shaukat_khanum.db). Run docker-compose up -d + setup_postgresql.py to switch to live PostgreSQL."
        />
      ) : null}
      {warnings.length > 0 ? (
        <Banner kind="warning" message={`Partial Network Degradation: ${warnings.join(' | ')}`} />
      ) : null}

      <View style={styles.kpiGrid}>
        <KpiCard
          title="Total Appointments"
          value={String(k.total_appointments || 0)}
          subtitle={`${k.local_appointments || 0} local • ${formatPKR(k.total_revenue)}`}
          icon="calendar-outline"
          color={COLORS.primary}
          light={COLORS.primaryLight}
        />
        <KpiCard
          title="Today's Visits"
          value={String(k.today_appointments || 0)}
          subtitle="Across all 3 hospitals"
          icon="time-outline"
          color={COLORS.emerald}
          light={COLORS.emeraldLight}
        />
        <KpiCard
          title="Cross-Hospital"
          value={String(k.cross_hospital_appointments || 0)}
          subtitle="Shared remote bookings"
          icon="git-compare-outline"
          color={COLORS.warning}
          light={COLORS.warningLight}
        />
        <KpiCard
          title="Patients / Doctors"
          value={`${k.total_patients || 0} / ${k.total_doctors || 0}`}
          subtitle={`${k.available_doctors || 0} specialists available`}
          icon="medkit-outline"
          color={COLORS.violet}
          light={COLORS.violetLight}
        />
        <KpiCard
          title="Pending Referrals"
          value={String(k.pending_referrals || 0)}
          subtitle={`${k.total_referrals || 0} total network referrals`}
          icon="paper-plane-outline"
          color="#E11D48"
          light="#FFE4E6"
        />
      </View>

      <Text style={styles.groupHeading}>DISTRIBUTED HOSPITAL DATABASE NODES</Text>
      <View style={[styles.nodesGrid, !isWide && { flexDirection: 'column' }]}>
        {(cluster.nodes || []).map((n) => {
          const h = HOSPITALS[n.code] || HOSPITALS.H1;
          const isCurrent = n.code === activeNode;
          const online = Boolean(n.online);
          const cnt = n.counts || {};
          return (
            <Card
              key={n.code}
              style={[
                styles.nodeCard,
                isCurrent && { borderColor: h.color, borderWidth: 1.8 },
              ]}
              accentColor={online ? h.color : COLORS.danger}
            >
              <View style={styles.nodeInner}>
                <View style={styles.nodeTop}>
                  <View style={{ flex: 1 }}>
                    <Text style={styles.nodeName}>{n.name}</Text>
                    <Text style={styles.nodeDb}>DB: {n.pg_dbname}  •  :{n.pg_port}</Text>
                  </View>
                  <Badge
                    label={online ? `Online ${n.latency_ms}ms` : 'Offline'}
                    fg={online ? '#15803D' : '#B91C1C'}
                    bg={online ? COLORS.successLight : COLORS.dangerLight}
                    dot={online ? COLORS.success : COLORS.danger}
                  />
                </View>

                <View style={styles.nodeStats}>
                  {[
                    ['Doctors', cnt.doctors || 0],
                    ['Patients', cnt.patients || 0],
                    ['Appts', cnt.appointments || 0],
                    ['Referrals', cnt.referrals || 0],
                  ].map(([lbl, val]) => (
                    <View key={lbl} style={styles.nodeStatItem}>
                      <Text style={styles.nodeStatVal}>{val}</Text>
                      <Text style={styles.nodeStatLbl}>{lbl}</Text>
                    </View>
                  ))}
                </View>

                <ActionButton
                  label={`Inspect ${h.shortName} Data`}
                  icon="arrow-forward-outline"
                  variant={isCurrent ? 'secondary' : 'outline'}
                  size="sm"
                  onPress={() => onInspectHospital(n.code)}
                  style={{ width: '100%' }}
                />
              </View>
            </Card>
          );
        })}
      </View>

      <View style={[styles.twoCol, !isWide && { flexDirection: 'column' }]}>
        <Card style={{ flex: 1.35, padding: 18 }}>
          <Text style={styles.cardTitle}>Appointments by Hospital Node</Text>
          <Text style={styles.cardSub}>Side-by-side comparison across the 3 databases</Text>
          <HospitalGroupedBarChart data={charts.by_hospital || []} />
        </Card>
        <Card style={{ flex: 1, padding: 18 }}>
          <Text style={styles.cardTitle}>Appointment Status Mix</Text>
          <Text style={styles.cardSub}>Combined distribution across the network</Text>
          <StatusStackedChart byStatus={charts.by_status || {}} />
        </Card>
      </View>

      <View style={[styles.twoCol, !isWide && { flexDirection: 'column' }]}>
        <Card style={{ flex: 1, padding: 18 }}>
          <Text style={styles.cardTitle}>7-Day Appointment Trend</Text>
          <Text style={styles.cardSub}>Daily visits centered on today (emerald)</Text>
          <TrendBarChart data={charts.trend_7d || []} />
        </Card>
        <Card style={{ flex: 1, padding: 18 }}>
          <Text style={styles.cardTitle}>Top Medical Departments</Text>
          <Text style={styles.cardSub}>Highest demand specialties across all 3 hospitals</Text>
          <DepartmentProgressChart items={charts.by_department || []} />
        </Card>
      </View>

      <View style={[styles.twoCol, !isWide && { flexDirection: 'column' }]}>
        <Card style={{ flex: 1.4, padding: 18 }}>
          <View style={styles.cardHeaderRow}>
            <Text style={styles.cardTitle}>Upcoming Appointments</Text>
            <TouchableOpacity onPress={() => onNavigate('appointments')}>
              <Text style={styles.linkText}>View All →</Text>
            </TouchableOpacity>
          </View>
          <View style={{ gap: 9, marginTop: 6 }}>
            {upcoming.length === 0 ? (
              <EmptyState icon="calendar-clear-outline" title="No upcoming visits" />
            ) : (
              upcoming.slice(0, 6).map((a) => (
                <View key={a.appointment_code} style={styles.upItem}>
                  <View style={{ flex: 1 }}>
                    <View style={styles.upTop}>
                      <Text style={styles.upPatient}>{a.patient_name}</Text>
                      {a.is_cross_hospital ? (
                        <Badge label={`⇄ ${a.origin_hospital} → ${a.hospital_code}`} fg={COLORS.amber} bg={COLORS.amberBg} />
                      ) : (
                        <HospitalPill code={a.hospital_code} compact />
                      )}
                    </View>
                    <Text style={styles.upMeta}>
                      {a.doctor_name}  •  {a.department}  •  {a.appointment_date} {a.appointment_time}
                    </Text>
                  </View>
                  <StatusBadge status={a.status} />
                </View>
              ))
            )}
          </View>
        </Card>

        <Card style={{ flex: 1, padding: 18 }}>
          <View style={styles.cardHeaderRow}>
            <Text style={styles.cardTitle}>Cross-Hospital Activity</Text>
            <TouchableOpacity onPress={() => onNavigate('cluster')}>
              <Text style={styles.linkText}>Monitor →</Text>
            </TouchableOpacity>
          </View>
          <View style={{ gap: 10, marginTop: 6 }}>
            {activity.slice(0, 6).map((log, i) => {
              const bColor =
                log.action_type === 'CROSS_BOOK' ? COLORS.warning :
                log.action_type === 'REFERRAL' ? COLORS.violet :
                log.action_type === 'CROSS_READ' ? COLORS.emerald : COLORS.primary;
              return (
                <View key={`${log.log_id || i}-${i}`} style={styles.actItem}>
                  <View style={[styles.actDot, { backgroundColor: bColor }]} />
                  <View style={{ flex: 1 }}>
                    <Text style={styles.actDesc}>{log.description}</Text>
                    <Text style={styles.actMeta}>
                      {log.action_type}  •  {log.hospital_code}  •  {log.actor}
                    </Text>
                  </View>
                </View>
              );
            })}
          </View>
        </Card>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  scroll: { flex: 1, backgroundColor: COLORS.bg },
  container: { padding: 20, gap: 14, paddingBottom: 36 },

  hero: { backgroundColor: '#0F172A', borderRadius: 18, overflow: 'hidden' },
  heroAccent: { height: 4, width: '100%' },
  heroBody: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: 22, gap: 16 },
  heroPillRow: { flexDirection: 'row', gap: 8, marginBottom: 10, flexWrap: 'wrap' },
  heroTitle: { color: '#FFFFFF', fontSize: 23, fontWeight: '800', letterSpacing: -0.4 },
  heroSub: { color: '#94A3B8', fontSize: 13, marginTop: 4 },
  heroActions: { flexDirection: 'row', gap: 8, flexWrap: 'wrap' },

  kpiGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  groupHeading: { fontSize: 11, fontWeight: '800', color: COLORS.textMuted, letterSpacing: 0.7, marginTop: 4 },
  nodesGrid: { flexDirection: 'row', gap: 12 },
  nodeCard: { flex: 1 },
  nodeInner: { padding: 16 },
  nodeTop: { flexDirection: 'row', alignItems: 'flex-start', justifyContent: 'space-between', gap: 8 },
  nodeName: { fontSize: 15.5, fontWeight: '800', color: COLORS.text },
  nodeDb: { fontSize: 11.5, color: COLORS.textMuted, marginTop: 2 },
  nodeStats: { flexDirection: 'row', backgroundColor: COLORS.cardAlt, borderRadius: 10, paddingVertical: 10, marginVertical: 12, borderWidth: 1, borderColor: COLORS.border },
  nodeStatItem: { flex: 1, alignItems: 'center' },
  nodeStatVal: { fontSize: 16, fontWeight: '800', color: COLORS.text },
  nodeStatLbl: { fontSize: 10.5, color: COLORS.textMuted, marginTop: 1 },

  twoCol: { flexDirection: 'row', gap: 12 },
  cardHeaderRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 },
  cardTitle: { fontSize: 15.5, fontWeight: '800', color: COLORS.text },
  cardSub: { fontSize: 12, color: COLORS.textMuted, marginTop: 2, marginBottom: 12 },
  linkText: { fontSize: 12.5, fontWeight: '700', color: COLORS.primary },

  upItem: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 10, padding: 11, borderRadius: 11, backgroundColor: COLORS.cardAlt, borderWidth: 1, borderColor: COLORS.border },
  upTop: { flexDirection: 'row', alignItems: 'center', gap: 8, flexWrap: 'wrap' },
  upPatient: { fontSize: 13.5, fontWeight: '700', color: COLORS.text },
  upMeta: { fontSize: 11.5, color: COLORS.textSecondary, marginTop: 3 },

  actItem: { flexDirection: 'row', alignItems: 'flex-start', gap: 10, paddingVertical: 6, borderBottomWidth: 1, borderBottomColor: COLORS.border },
  actDot: { width: 9, height: 9, borderRadius: 5, marginTop: 5 },
  actDesc: { fontSize: 12.5, color: COLORS.text, lineHeight: 17 },
  actMeta: { fontSize: 10.5, color: COLORS.textMuted, marginTop: 2, fontWeight: '600' },
});
