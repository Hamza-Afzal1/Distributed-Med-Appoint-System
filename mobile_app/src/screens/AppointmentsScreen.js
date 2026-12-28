import React, { useCallback, useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { api } from '../api';
import { APPOINTMENT_STATUSES, COLORS, HOSPITALS, formatPKR } from '../theme';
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

export default function AppointmentsScreen({ activeNode, actor, refreshKey, onOpenBook, onToast }) {
  const [hospital, setHospital] = useState(activeNode || 'H1');
  const [status, setStatus] = useState('ALL');
  const [search, setSearch] = useState('');
  const [items, setItems] = useState([]);
  const [warnings, setWarnings] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (activeNode) {
      setHospital(activeNode);
    }
  }, [activeNode]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getAppointments({
        hospital,
        status,
        search,
        active_node: activeNode,
      });
      setItems(res.items || []);
      setWarnings(res.warnings || []);
    } catch (err) {
      onToast(err.message, 'error');
    } finally {
      setLoading(false);
    }
  }, [hospital, status, search, activeNode, onToast]);

  useEffect(() => {
    load();
  }, [load, refreshKey]);

  const changeStatus = async (item, newStatus) => {
    try {
      await api.updateAppointment(item.hospital_code, item.appointment_code, { status: newStatus }, actor);
      onToast(`${item.appointment_code} marked ${newStatus}`, 'success');
      load();
    } catch (err) {
      onToast(err.message, 'error');
    }
  };

  const remove = async (item) => {
    try {
      await api.deleteAppointment(item.hospital_code, item.appointment_code, actor);
      onToast(`Deleted ${item.appointment_code}`, 'info');
      load();
    } catch (err) {
      onToast(err.message, 'error');
    }
  };

  return (
    <ScrollView style={styles.scroll} contentContainerStyle={styles.container}>
      <SectionTitle
        title="Appointments Management"
        subtitle="Schedule local or cross-hospital slots with live conflict prevention"
        right={
          <>
            <ActionButton label="Book New Appointment" icon="add-circle-outline" onPress={onOpenBook} />
            <ActionButton icon="refresh" variant="secondary" onPress={load} loading={loading} />
          </>
        }
      />

      {warnings.length > 0 ? <Banner kind="warning" message={`Offline nodes: ${warnings.join(' | ')}`} /> : null}

      <Card style={{ padding: 14, gap: 10 }}>
        <View style={styles.filterRow}>
          <FilterChips
            options={[
              { value: 'ALL', label: 'All Hospitals' },
              { value: 'H1', label: 'H1 Aziz Fatima', color: HOSPITALS.H1.color },
              { value: 'H2', label: 'H2 Faisal', color: HOSPITALS.H2.color },
              { value: 'H3', label: 'H3 Shaukat Khanum', color: HOSPITALS.H3.color },
            ]}
            selected={hospital}
            onSelect={setHospital}
          />
          <SearchBar value={search} onChangeText={setSearch} onSubmit={load} placeholder="Search patient, doctor, code..." style={{ flex: 1, minWidth: 210 }} />
        </View>
        <FilterChips options={['ALL', ...APPOINTMENT_STATUSES]} selected={status} onSelect={setStatus} accentColor={COLORS.sidebar} />
      </Card>

      {loading ? (
        <LoadingState text="Loading appointments across all 3 hospital DBs..." />
      ) : items.length === 0 ? (
        <EmptyState icon="calendar-clear-outline" title="No appointments match filters" subtitle="Try clearing filters or book a new slot." />
      ) : (
        <View style={{ gap: 11 }}>
          {items.map((a) => {
            const stripe = a.is_cross_hospital ? '#F59E0B' : HOSPITALS[a.hospital_code]?.color || COLORS.primary;
            return (
              <Card key={a.appointment_code} style={styles.card} accentColor={stripe}>
                <View style={styles.topRow}>
                  <View style={styles.pills}>
                    <Text style={styles.code}>{a.appointment_code}</Text>
                    {a.is_cross_hospital ? (
                      <Badge label={`⇄ ${a.origin_hospital} → ${a.hospital_code}`} fg={COLORS.amber} bg={COLORS.amberBg} />
                    ) : (
                      <HospitalPill code={a.hospital_code} />
                    )}
                    <Badge label={a.visit_type} fg={COLORS.textSecondary} bg="#F1F5F9" />
                  </View>
                  <StatusBadge status={a.status} />
                </View>

                <View style={styles.midRow}>
                  <View style={{ flex: 1 }}>
                    <Text style={styles.patient}>{a.patient_name} <Text style={styles.ghid}>({a.global_health_id})</Text></Text>
                    <Text style={styles.doctor}>{a.doctor_name}  •  {a.department}</Text>
                    <Text style={styles.reason}>Reason: {a.reason}</Text>
                  </View>
                  <View style={styles.slotBox}>
                    <Text style={styles.slotDate}>{a.appointment_date}</Text>
                    <Text style={styles.slotTime}>{a.appointment_time}</Text>
                    <Text style={styles.fee}>{formatPKR(a.fee)}</Text>
                  </View>
                </View>

                <View style={styles.actions}>
                  <ActionButton label="Confirm" icon="checkmark-outline" variant="softSuccess" size="sm" onPress={() => changeStatus(a, 'Confirmed')} />
                  <ActionButton label="Complete" icon="star-outline" variant="outline" size="sm" onPress={() => changeStatus(a, 'Completed')} />
                  <ActionButton label="Cancel" icon="close-outline" variant="softWarning" size="sm" onPress={() => changeStatus(a, 'Cancelled')} />
                  <ActionButton icon="trash-outline" variant="softDanger" size="sm" onPress={() => remove(a)} style={{ marginLeft: 'auto' }} />
                </View>
              </Card>
            );
          })}
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  scroll: { flex: 1, backgroundColor: COLORS.bg },
  container: { padding: 20, gap: 14, paddingBottom: 36 },
  filterRow: { flexDirection: 'row', alignItems: 'center', gap: 12, flexWrap: 'wrap' },
  card: { padding: 15 },
  topRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' },
  pills: { flexDirection: 'row', alignItems: 'center', gap: 8, flexWrap: 'wrap' },
  code: { fontSize: 12.5, fontWeight: '800', color: COLORS.textSecondary },
  midRow: { flexDirection: 'row', alignItems: 'center', gap: 12, marginTop: 10, flexWrap: 'wrap' },
  patient: { fontSize: 16, fontWeight: '800', color: COLORS.text },
  ghid: { fontSize: 12, fontWeight: '600', color: COLORS.textMuted },
  doctor: { fontSize: 13, fontWeight: '600', color: COLORS.textSecondary, marginTop: 2 },
  reason: { fontSize: 12, color: COLORS.textMuted, marginTop: 3 },
  slotBox: { backgroundColor: COLORS.cardAlt, borderRadius: 11, borderWidth: 1, borderColor: COLORS.border, paddingHorizontal: 14, paddingVertical: 8, alignItems: 'flex-end', minWidth: 118 },
  slotDate: { fontSize: 11.5, fontWeight: '700', color: COLORS.textSecondary },
  slotTime: { fontSize: 16, fontWeight: '800', color: COLORS.primary },
  fee: { fontSize: 11.5, fontWeight: '700', color: COLORS.text, marginTop: 2 },
  actions: { flexDirection: 'row', gap: 8, marginTop: 12, paddingTop: 10, borderTopWidth: 1, borderTopColor: COLORS.border, flexWrap: 'wrap' },
});
