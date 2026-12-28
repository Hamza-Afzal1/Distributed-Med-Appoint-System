import React, { useCallback, useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Text, View } from 'react-native';
import { api } from '../api';
import { COLORS, DEPARTMENTS, HOSPITALS, NODE_ORDER, formatPKR } from '../theme';
import {
  ActionButton,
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

function initials(name = '') {
  return name.replace(/^Dr\.\s*/i, '').split(' ').slice(0, 2).map((w) => w[0] || '').join('').toUpperCase() || 'DR';
}

export default function DoctorsScreen({ activeNode, actor, onBookDoctor, onToast }) {
  const [hospital, setHospital] = useState('ALL');
  const [department, setDepartment] = useState('ALL');
  const [search, setSearch] = useState('');
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showAdd, setShowAdd] = useState(false);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    hospital_code: activeNode, full_name: '', department: 'Cardiology', specialization: '',
    qualification: 'MBBS, FCPS', consultation_fee: '2500', working_days: 'Mon-Fri', room_no: 'A-101',
  });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getDoctors({ hospital, department: department === 'ALL' ? '' : department, search, active_node: activeNode });
      setItems(res.items || []);
    } catch (err) {
      onToast(err.message, 'error');
    } finally {
      setLoading(false);
    }
  }, [hospital, department, search, activeNode, onToast]);

  useEffect(() => {
    load();
  }, [load]);

  const toggleStatus = async (doc) => {
    const next = doc.status === 'Available' ? 'On Leave' : 'Available';
    try {
      await api.updateDoctor(doc.hospital_code, doc.doctor_code, { status: next }, actor);
      onToast(`${doc.full_name} set to ${next}`, 'success');
      load();
    } catch (err) {
      onToast(err.message, 'error');
    }
  };

  const addDoctor = async () => {
    if (!form.full_name.trim()) {
      onToast('Doctor name is required.', 'warning');
      return;
    }
    setSaving(true);
    try {
      await api.createDoctor({ ...form, consultation_fee: Number(form.consultation_fee || 2000) }, actor);
      onToast(`Added ${form.full_name} to ${HOSPITALS[form.hospital_code].name}`, 'success');
      setShowAdd(false);
      setForm({ ...form, full_name: '', specialization: '' });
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
        title="Doctors Directory"
        subtitle="Browse 18+ specialists across Aziz Fatima, Faisal Hospital & Shaukat Khanum"
        right={<ActionButton label="Add Doctor" icon="add-circle-outline" onPress={() => { setForm({ ...form, hospital_code: activeNode }); setShowAdd(true); }} />}
      />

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
          <SearchBar value={search} onChangeText={setSearch} onSubmit={load} placeholder="Search doctor or specialty..." style={{ flex: 1, minWidth: 210 }} />
        </View>
        <FilterChips options={['ALL', ...DEPARTMENTS]} selected={department} onSelect={setDepartment} accentColor={COLORS.sidebar} />
      </Card>

      {loading ? (
        <LoadingState text="Loading specialists across all 3 hospitals..." />
      ) : items.length === 0 ? (
        <EmptyState icon="medkit-outline" title="No doctors match filters" />
      ) : (
        <View style={styles.grid}>
          {items.map((d) => {
            const h = HOSPITALS[d.hospital_code] || HOSPITALS.H1;
            return (
              <Card key={d.doctor_code} style={styles.card} accentColor={h.color}>
                <View style={styles.topRow}>
                  <View style={[styles.avatar, { backgroundColor: h.light }]}>
                    <Text style={[styles.avatarText, { color: h.color }]}>{initials(d.full_name)}</Text>
                  </View>
                  <View style={{ flex: 1 }}>
                    <Text style={styles.name}>{d.full_name}</Text>
                    <Text style={styles.spec}>{d.department}  •  {d.qualification}</Text>
                  </View>
                  <StatusBadge status={d.status} />
                </View>

                <View style={{ marginTop: 10, gap: 4 }}>
                  <HospitalPill code={d.hospital_code} />
                  <Text style={styles.meta}>{d.specialization}  •  Room {d.room_no || '—'}</Text>
                  <Text style={styles.meta}>{d.working_days}  •  {d.shift_start} – {d.shift_end}</Text>
                </View>

                <View style={styles.footer}>
                  <Text style={styles.fee}>{formatPKR(d.consultation_fee)}</Text>
                  <View style={{ flexDirection: 'row', gap: 6 }}>
                    <ActionButton
                      label={d.status === 'Available' ? 'Leave' : 'Available'}
                      variant="secondary"
                      size="sm"
                      onPress={() => toggleStatus(d)}
                    />
                    <ActionButton label="Book Slot" icon="calendar-outline" size="sm" onPress={() => onBookDoctor(d)} />
                  </View>
                </View>
              </Card>
            );
          })}
        </View>
      )}

      <ModalSheet
        visible={showAdd}
        title="Add Specialist / Doctor"
        subtitle="Creates the doctor directly on the selected hospital database"
        onClose={() => setShowAdd(false)}
        footer={
          <>
            <ActionButton label="Cancel" variant="secondary" onPress={() => setShowAdd(false)} />
            <ActionButton label="Add Doctor" icon="checkmark-circle-outline" loading={saving} onPress={addDoctor} />
          </>
        }
      >
        <FormField label="Hospital Node DB">
          <FilterChips
            options={NODE_ORDER.map((c) => ({ value: c, label: `${c} ${HOSPITALS[c].shortName}`, color: HOSPITALS[c].color }))}
            selected={form.hospital_code}
            onSelect={(v) => setForm({ ...form, hospital_code: v })}
          />
        </FormField>
        <FormField label="Full Name *"><StyledInput value={form.full_name} onChangeText={(v) => setForm({ ...form, full_name: v })} placeholder="e.g., Dr. Ali Hassan" /></FormField>
        <FormField label="Department"><FilterChips options={DEPARTMENTS} selected={form.department} onSelect={(v) => setForm({ ...form, department: v })} /></FormField>
        <View style={{ flexDirection: 'row', gap: 10 }}>
          <FormField label="Qualification" style={{ flex: 1 }}><StyledInput value={form.qualification} onChangeText={(v) => setForm({ ...form, qualification: v })} /></FormField>
          <FormField label="Fee (PKR)" style={{ flex: 1 }}><StyledInput value={form.consultation_fee} keyboardType="numeric" onChangeText={(v) => setForm({ ...form, consultation_fee: v })} /></FormField>
        </View>
        <View style={{ flexDirection: 'row', gap: 10 }}>
          <FormField label="Working Days" style={{ flex: 1 }}><StyledInput value={form.working_days} onChangeText={(v) => setForm({ ...form, working_days: v })} /></FormField>
          <FormField label="Room No." style={{ flex: 1 }}><StyledInput value={form.room_no} onChangeText={(v) => setForm({ ...form, room_no: v })} /></FormField>
        </View>
      </ModalSheet>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  scroll: { flex: 1, backgroundColor: COLORS.bg },
  container: { padding: 20, gap: 14, paddingBottom: 36 },
  filterRow: { flexDirection: 'row', alignItems: 'center', gap: 12, flexWrap: 'wrap' },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  card: { flex: 1, minWidth: 295, padding: 15 },
  topRow: { flexDirection: 'row', alignItems: 'center', gap: 11 },
  avatar: { width: 44, height: 44, borderRadius: 14, alignItems: 'center', justifyContent: 'center' },
  avatarText: { fontSize: 15, fontWeight: '800' },
  name: { fontSize: 15, fontWeight: '800', color: COLORS.text },
  spec: { fontSize: 12, color: COLORS.textSecondary, marginTop: 1 },
  meta: { fontSize: 12, color: COLORS.textMuted, marginTop: 2 },
  footer: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: 14, paddingTop: 11, borderTopWidth: 1, borderTopColor: COLORS.border },
  fee: { fontSize: 15, fontWeight: '800', color: COLORS.text },
});
