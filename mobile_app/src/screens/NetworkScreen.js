import React, { useCallback, useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { api } from '../api';
import { COLORS, HOSPITALS, formatPKR } from '../theme';
import {
  ActionButton,
  Badge,
  Banner,
  Card,
  EmptyState,
  FilterChips,
  HospitalPill,
  LoadingState,
  SearchBar,
  SectionTitle,
  StatusBadge,
} from '../components/UI';

export default function NetworkScreen({ activeNode, initialScope = 'peers', onBookRemote, onToast }) {
  const [scope, setScope] = useState(initialScope);
  const [tab, setTab] = useState('doctors');
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [health, setHealth] = useState(null);
  const [doctors, setDoctors] = useState([]);
  const [patients, setPatients] = useState([]);
  const [appointments, setAppointments] = useState([]);
  const [referrals, setReferrals] = useState([]);
  const [warnings, setWarnings] = useState([]);

  useEffect(() => {
    setScope(initialScope);
  }, [initialScope]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [h, d, p, a, r] = await Promise.all([
        api.getHealth(),
        api.getDoctors({ hospital: 'ALL', scope, search, active_node: activeNode }),
        api.getPatients({ hospital: 'ALL', scope, search, active_node: activeNode }),
        api.getAppointments({ hospital: 'ALL', scope, search, active_node: activeNode }),
        api.getReferrals({ hospital: 'ALL', active_node: activeNode }),
      ]);
      setHealth(h);
      setDoctors(d.items || []);
      setPatients(p.items || []);
      setAppointments(a.items || []);
      setReferrals(r.items || []);
      setWarnings([...new Set([...(d.warnings || []), ...(p.warnings || []), ...(a.warnings || [])])]);
    } catch (err) {
      onToast(err.message, 'error');
    } finally {
      setLoading(false);
    }
  }, [activeNode, scope, search, onToast]);

  useEffect(() => {
    load();
  }, [load]);

  const nodes = (health?.nodes || []).filter((n) => scope === 'all' || n.code !== activeNode);

  return (
    <ScrollView style={styles.scroll} contentContainerStyle={styles.container}>
      <SectionTitle
        title="Other Hospitals Data Explorer"
        subtitle={`Operating from ${HOSPITALS[activeNode]?.name} — directly reading peer hospital databases`}
        right={
          <ActionButton label="Query Remote Nodes" icon="sync" onPress={load} loading={loading} />
        }
      />

      {warnings.length > 0 ? <Banner kind="warning" message={`Offline nodes skipped: ${warnings.join(' | ')}`} /> : null}

      <View style={styles.peerGrid}>
        {nodes.map((n) => {
          const h = HOSPITALS[n.code] || HOSPITALS.H1;
          const isLocal = n.code === activeNode;
          return (
            <Card key={n.code} style={{ flex: 1, minWidth: 260 }} accentColor={n.online ? h.color : COLORS.danger}>
              <View style={{ padding: 15 }}>
                <View style={styles.rowBetween}>
                  <Text style={styles.peerTitle}>{n.name}</Text>
                  <Badge
                    label={isLocal ? 'LOCAL DB' : 'REMOTE PEER DB'}
                    fg={h.color}
                    bg={h.light}
                  />
                </View>
                <Text style={styles.peerMeta}>
                  {n.pg_dbname}  •  {n.pg_host}:{n.pg_port}  •  {n.online ? `${n.latency_ms}ms` : 'Offline'}
                </Text>
                <Text style={styles.peerCounts}>
                  {n.counts?.doctors || 0} Doctors   •   {n.counts?.patients || 0} Patients   •   {n.counts?.appointments || 0} Appointments
                </Text>
              </View>
            </Card>
          );
        })}
      </View>

      <Card style={{ padding: 14 }}>
        <View style={styles.controlsRow}>
          <FilterChips
            options={[
              { value: 'peers', label: 'Other Hospitals Only' },
              { value: 'all', label: 'All 3 Hospitals (Federated)' },
            ]}
            selected={scope}
            onSelect={setScope}
          />
          <SearchBar
            value={search}
            onChangeText={setSearch}
            onSubmit={load}
            placeholder="Search doctors, patients, GHID..."
            style={{ flex: 1, minWidth: 220 }}
          />
        </View>
        <View style={{ marginTop: 10 }}>
          <FilterChips
            options={[
              { value: 'doctors', label: `Peer Doctors (${doctors.length})` },
              { value: 'patients', label: `Peer Patients (${patients.length})` },
              { value: 'appointments', label: `Peer Appointments (${appointments.length})` },
              { value: 'referrals', label: `Shared Referrals (${referrals.length})` },
            ]}
            selected={tab}
            onSelect={setTab}
            accentColor={COLORS.sidebar}
          />
        </View>
      </Card>

      {loading ? (
        <LoadingState text="Querying peer hospital databases..." />
      ) : tab === 'doctors' ? (
        <View style={styles.listGrid}>
          {doctors.length === 0 ? <EmptyState title="No peer doctors found" /> : doctors.map((d) => (
            <Card key={d.doctor_code} style={styles.itemCard} accentColor={HOSPITALS[d.hospital_code]?.color}>
              <View style={{ padding: 15 }}>
                <View style={styles.rowBetween}>
                  <HospitalPill code={d.hospital_code} />
                  <StatusBadge status={d.status} />
                </View>
                <Text style={styles.itemName}>{d.full_name}</Text>
                <Text style={styles.itemSub}>{d.department}  •  {d.specialization}</Text>
                <Text style={styles.itemMeta}>DB: {d.source_db}  •  {d.working_days} {d.shift_start}-{d.shift_end}</Text>
                <View style={[styles.rowBetween, { marginTop: 12 }]}>
                  <Text style={styles.feeText}>{formatPKR(d.consultation_fee)}</Text>
                  <ActionButton
                    label="Book Remote Slot"
                    icon="calendar-outline"
                    size="sm"
                    onPress={() => onBookRemote(d)}
                  />
                </View>
              </View>
            </Card>
          ))}
        </View>
      ) : tab === 'patients' ? (
        <View style={styles.listGrid}>
          {patients.length === 0 ? <EmptyState title="No peer patients found" /> : patients.map((p) => (
            <Card key={p.global_health_id} style={styles.itemCard} accentColor={HOSPITALS[p.home_hospital]?.color}>
              <View style={{ padding: 15 }}>
                <View style={styles.rowBetween}>
                  <HospitalPill code={p.home_hospital} />
                  <Badge label={p.blood_group} fg={COLORS.danger} bg={COLORS.dangerLight} />
                </View>
                <Text style={styles.itemName}>{p.full_name}</Text>
                <Text style={styles.itemSub}>{p.global_health_id}  •  {p.gender}  •  DOB {p.date_of_birth}</Text>
                <Text style={styles.itemMeta}>Allergies: {p.allergies}  •  Conditions: {p.chronic_conditions}</Text>
                <Text style={styles.itemMeta}>Source DB: {p.source_db}</Text>
              </View>
            </Card>
          ))}
        </View>
      ) : tab === 'appointments' ? (
        <View style={{ gap: 10 }}>
          {appointments.length === 0 ? <EmptyState title="No peer appointments found" /> : appointments.map((a) => (
            <Card key={a.appointment_code} style={{ padding: 14 }} accentColor={a.is_cross_hospital ? '#F59E0B' : HOSPITALS[a.hospital_code]?.color}>
              <View style={styles.rowBetween}>
                <View style={{ flexDirection: 'row', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
                  <Text style={styles.codeText}>{a.appointment_code}</Text>
                  {a.is_cross_hospital ? (
                    <Badge label={`⇄ ${a.origin_hospital} → ${a.hospital_code}`} fg={COLORS.amber} bg={COLORS.amberBg} />
                  ) : (
                    <HospitalPill code={a.hospital_code} />
                  )}
                </View>
                <StatusBadge status={a.status} />
              </View>
              <Text style={[styles.itemName, { marginTop: 8 }]}>{a.patient_name}  <Text style={styles.itemMeta}>({a.global_health_id})</Text></Text>
              <Text style={styles.itemSub}>{a.doctor_name}  •  {a.department}  •  {a.appointment_date} at {a.appointment_time}</Text>
              <Text style={styles.itemMeta}>Reason: {a.reason}  •  Source DB: {a.source_db}</Text>
            </Card>
          ))}
        </View>
      ) : (
        <View style={{ gap: 10 }}>
          {referrals.length === 0 ? <EmptyState title="No referrals found" /> : referrals.map((r) => (
            <Card key={r.referral_code} style={{ padding: 14 }} accentColor={r.priority === 'Emergency' ? COLORS.danger : COLORS.violet}>
              <View style={styles.rowBetween}>
                <View style={{ flexDirection: 'row', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
                  <Text style={styles.codeText}>{r.referral_code}</Text>
                  <Badge label={`${r.from_hospital} → ${r.to_hospital}`} fg={COLORS.violet} bg={COLORS.violetLight} />
                  <StatusBadge status={r.priority} />
                </View>
                <StatusBadge status={r.status} />
              </View>
              <Text style={[styles.itemName, { marginTop: 8 }]}>{r.patient_name}  •  {r.target_department}</Text>
              <Text style={styles.itemSub}>{r.diagnosis}</Text>
            </Card>
          ))}
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  scroll: { flex: 1, backgroundColor: COLORS.bg },
  container: { padding: 20, gap: 14, paddingBottom: 36 },
  peerGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  peerTitle: { fontSize: 15, fontWeight: '800', color: COLORS.text },
  peerMeta: { fontSize: 11.5, color: COLORS.textMuted, marginTop: 5 },
  peerCounts: { fontSize: 12.5, fontWeight: '700', color: COLORS.textSecondary, marginTop: 7 },
  controlsRow: { flexDirection: 'row', alignItems: 'center', gap: 12, flexWrap: 'wrap' },
  listGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  itemCard: { flex: 1, minWidth: 280 },
  rowBetween: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' },
  itemName: { fontSize: 15.5, fontWeight: '800', color: COLORS.text, marginTop: 10 },
  itemSub: { fontSize: 12.5, color: COLORS.textSecondary, marginTop: 3 },
  itemMeta: { fontSize: 11.5, color: COLORS.textMuted, marginTop: 3 },
  feeText: { fontSize: 15, fontWeight: '800', color: COLORS.text },
  codeText: { fontSize: 12.5, fontWeight: '800', color: COLORS.textSecondary },
});
