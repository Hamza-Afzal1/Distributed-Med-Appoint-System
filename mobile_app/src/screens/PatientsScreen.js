import React, { useCallback, useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { api } from '../api';
import { BLOOD_GROUPS, COLORS, HOSPITALS, NODE_ORDER } from '../theme';
import {
  ActionButton,
  Badge,
  Card,
  EmptyState,
  FilterChips,
  FormField,
  HospitalPill,
  LoadingState,
  ModalSheet,
  SearchBar,
  SectionTitle,
  StatusBadge,
  StyledInput,
} from '../components/UI';

export default function PatientsScreen({ activeNode, actor, onBookPatient, onToast }) {
  const [hospital, setHospital] = useState('ALL');
  const [search, setSearch] = useState('');
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({
    home_hospital: activeNode, full_name: '', date_of_birth: '1992-05-15', gender: 'Female',
    blood_group: 'O+', phone: '', email: '', allergies: 'None', chronic_conditions: 'None',
  });
  const [saving, setSaving] = useState(false);

  const [history, setHistory] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getPatients({ hospital, search, active_node: activeNode });
      setItems(res.items || []);
    } catch (err) {
      onToast(err.message, 'error');
    } finally {
      setLoading(false);
    }
  }, [hospital, search, activeNode, onToast]);

  useEffect(() => {
    load();
  }, [load]);

  const openHistory = async (pat) => {
    try {
      const res = await api.getPatientHistory(pat.global_health_id, activeNode);
      setHistory(res);
    } catch (err) {
      onToast(err.message, 'error');
    }
  };

  const registerPatient = async () => {
    if (!form.full_name.trim() || !form.phone.trim()) {
      onToast('Full name and phone are required.', 'warning');
      return;
    }
    setSaving(true);
    try {
      const created = await api.createPatient(form, actor);
      onToast(`Registered ${created.full_name} (${created.global_health_id})`, 'success');
      setShowAdd(false);
      setForm({ ...form, full_name: '', phone: '', email: '' });
      load();
    } catch (err) {
      onToast(err.message, 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <ScrollView style={styles.scroll} contentContainerStyle={styles.container}>
      <SectionTitle
        title="Federated Patient Directory"
        subtitle="Global Health IDs unify records across Aziz Fatima, Faisal Hospital & Shaukat Khanum"
        right={
          <ActionButton label="Register Patient" icon="person-add-outline" onPress={() => { setForm({ ...form, home_hospital: activeNode }); setShowAdd(true); }} />
        }
      />

      <Card style={{ padding: 14 }}>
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
          <SearchBar value={search} onChangeText={setSearch} onSubmit={load} placeholder="Search name, GHID, phone..." style={{ flex: 1, minWidth: 210 }} />
        </View>
      </Card>

      {loading ? (
        <LoadingState text="Loading federated patient directory..." />
      ) : items.length === 0 ? (
        <EmptyState icon="people-outline" title="No patients found" />
      ) : (
        <View style={styles.grid}>
          {items.map((p) => {
            const hasAllergy = p.allergies && p.allergies.toLowerCase() !== 'none';
            return (
              <Card key={p.global_health_id} style={styles.card} accentColor={HOSPITALS[p.home_hospital]?.color}>
                <View style={styles.rowBetween}>
                  <HospitalPill code={p.home_hospital} />
                  <Badge label={p.blood_group} fg="#B91C1C" bg="#FEE2E2" />
                </View>
                <Text style={styles.name}>{p.full_name}</Text>
                <Text style={styles.ghid}>{p.global_health_id}  •  {p.gender}  •  DOB {p.date_of_birth}</Text>
                <Text style={styles.meta}>Phone: {p.phone}</Text>
                <View style={{ flexDirection: 'row', gap: 6, flexWrap: 'wrap', marginTop: 8 }}>
                  <Badge
                    label={`Allergy: ${p.allergies}`}
                    fg={hasAllergy ? '#B45309' : '#475569'}
                    bg={hasAllergy ? '#FEF3C7' : '#F1F5F9'}
                  />
                  {p.chronic_conditions && p.chronic_conditions.toLowerCase() !== 'none' ? (
                    <Badge label={p.chronic_conditions} fg="#4338CA" bg="#EEF2FF" />
                  ) : null}
                </View>
                <View style={styles.btnRow}>
                  <ActionButton label="Cross-DB History" icon="document-text-outline" variant="outline" size="sm" onPress={() => openHistory(p)} />
                  <ActionButton label="Book Visit" icon="calendar-outline" variant="primary" size="sm" onPress={() => onBookPatient(p)} />
                </View>
              </Card>
            );
          })}
        </View>
      )}

      <ModalSheet
        visible={showAdd}
        title="Register New Patient"
        subtitle="A unique Global Health ID will be assigned across all 3 hospitals"
        onClose={() => setShowAdd(false)}
        footer={
          <>
            <ActionButton label="Cancel" variant="secondary" onPress={() => setShowAdd(false)} />
            <ActionButton label="Register Patient" icon="checkmark-circle-outline" loading={saving} onPress={registerPatient} />
          </>
        }
      >
        <FormField label="Home Hospital DB">
          <FilterChips
            options={NODE_ORDER.map((c) => ({ value: c, label: `${c} ${HOSPITALS[c].shortName}`, color: HOSPITALS[c].color }))}
            selected={form.home_hospital}
            onSelect={(v) => setForm({ ...form, home_hospital: v })}
          />
        </FormField>
        <FormField label="Full Name *"><StyledInput value={form.full_name} onChangeText={(v) => setForm({ ...form, full_name: v })} placeholder="e.g., Bilal Raza" /></FormField>
        <View style={{ flexDirection: 'row', gap: 10 }}>
          <FormField label="DOB (YYYY-MM-DD)" style={{ flex: 1 }}><StyledInput value={form.date_of_birth} onChangeText={(v) => setForm({ ...form, date_of_birth: v })} /></FormField>
          <FormField label="Phone *" style={{ flex: 1 }}><StyledInput value={form.phone} onChangeText={(v) => setForm({ ...form, phone: v })} placeholder="+92 300 ..." /></FormField>
        </View>
        <FormField label="Gender">
          <FilterChips options={['Female', 'Male', 'Other']} selected={form.gender} onSelect={(v) => setForm({ ...form, gender: v })} />
        </FormField>
        <FormField label="Blood Group">
          <FilterChips options={BLOOD_GROUPS} selected={form.blood_group} onSelect={(v) => setForm({ ...form, blood_group: v })} accentColor={COLORS.danger} />
        </FormField>
        <FormField label="Allergies"><StyledInput value={form.allergies} onChangeText={(v) => setForm({ ...form, allergies: v })} /></FormField>
        <FormField label="Chronic Conditions"><StyledInput value={form.chronic_conditions} onChangeText={(v) => setForm({ ...form, chronic_conditions: v })} /></FormField>
      </ModalSheet>

      <ModalSheet
        visible={Boolean(history)}
        title={history ? `${history.patient.full_name} — Federated History` : ''}
        subtitle={history ? `${history.patient.global_health_id} • Home DB: ${history.patient.home_hospital_name}` : ''}
        onClose={() => setHistory(null)}
        width={680}
        footer={<ActionButton label="Close" variant="secondary" onPress={() => setHistory(null)} />}
      >
        {history ? (
          <View style={{ gap: 12 }}>
            <Text style={styles.histLabel}>APPOINTMENTS ACROSS ALL 3 HOSPITALS ({history.appointments.length})</Text>
            {history.appointments.length === 0 ? (
              <Text style={styles.meta}>No appointments found.</Text>
            ) : (
              history.appointments.map((a) => (
                <View key={a.appointment_code} style={styles.histItem}>
                  <View style={styles.rowBetween}>
                    <HospitalPill code={a.hospital_code} />
                    <StatusBadge status={a.status} />
                  </View>
                  <Text style={styles.histTitle}>{a.doctor_name}  •  {a.department}</Text>
                  <Text style={styles.meta}>{a.appointment_date} {a.appointment_time}  •  {a.reason}</Text>
                </View>
              ))
            )}
            <Text style={[styles.histLabel, { marginTop: 8 }]}>INTER-HOSPITAL REFERRALS ({history.referrals.length})</Text>
            {history.referrals.length === 0 ? (
              <Text style={styles.meta}>No referrals found.</Text>
            ) : (
              history.referrals.map((r) => (
                <View key={r.referral_code} style={styles.histItem}>
                  <View style={styles.rowBetween}>
                    <Badge label={`${r.from_hospital} → ${r.to_hospital}`} fg={COLORS.violet} bg={COLORS.violetLight} />
                    <StatusBadge status={r.status} />
                  </View>
                  <Text style={styles.histTitle}>{r.target_department}  •  {r.priority}</Text>
                  <Text style={styles.meta}>{r.diagnosis}</Text>
                </View>
              ))
            )}
          </View>
        ) : null}
      </ModalSheet>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  scroll: { flex: 1, backgroundColor: COLORS.bg },
  container: { padding: 20, gap: 14, paddingBottom: 36 },
  filterRow: { flexDirection: 'row', alignItems: 'center', gap: 12, flexWrap: 'wrap' },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  card: { flex: 1, minWidth: 290, padding: 15 },
  rowBetween: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 8 },
  name: { fontSize: 16, fontWeight: '800', color: COLORS.text, marginTop: 10 },
  ghid: { fontSize: 12, fontWeight: '600', color: COLORS.primary, marginTop: 2 },
  meta: { fontSize: 12, color: COLORS.textSecondary, marginTop: 3 },
  btnRow: { flexDirection: 'row', gap: 8, marginTop: 14 },
  histLabel: { fontSize: 10.5, fontWeight: '800', color: COLORS.textMuted, letterSpacing: 0.7 },
  histItem: { backgroundColor: COLORS.cardAlt, borderRadius: 11, borderWidth: 1, borderColor: COLORS.border, padding: 12, gap: 4 },
  histTitle: { fontSize: 13.5, fontWeight: '700', color: COLORS.text },
});
