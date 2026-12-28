import React, { useEffect, useMemo, useState } from 'react';
import { ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { api } from '../api';
import { COLORS, HOSPITALS, NODE_ORDER, VISIT_TYPES, formatPKR } from '../theme';
import { ActionButton, Banner, FilterChips, FormField, ModalSheet, StyledInput } from './UI';

function tomorrowIso() {
  const d = new Date();
  d.setDate(d.getDate() + 1);
  return d.toISOString().slice(0, 10);
}

export default function BookAppointmentModal({
  visible,
  onClose,
  activeNode,
  actor,
  presetDoctor,
  presetPatient,
  onBooked,
  onToast,
}) {
  const [patients, setPatients] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [targetHospital, setTargetHospital] = useState(activeNode);
  const [patientId, setPatientId] = useState('');
  const [doctorCode, setDoctorCode] = useState('');
  const [visitType, setVisitType] = useState('Consultation');
  const [dateStr, setDateStr] = useState(tomorrowIso());
  const [slots, setSlots] = useState([]);
  const [selectedTime, setSelectedTime] = useState('10:00');
  const [reason, setReason] = useState('');
  const [notes, setNotes] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!visible) return;
    setError('');
    setReason('');
    setNotes('');
    setDateStr(tomorrowIso());
    const initH = presetDoctor?.hospital_code || activeNode;
    setTargetHospital(initH);

    Promise.all([
      api.getPatients({ hospital: 'ALL', active_node: activeNode }),
      api.getDoctors({ hospital: 'ALL', active_node: activeNode }),
    ])
      .then(([pRes, dRes]) => {
        const pList = pRes.items || [];
        const dList = dRes.items || [];
        setPatients(pList);
        setDoctors(dList);
        setPatientId(presetPatient?.global_health_id || pList[0]?.global_health_id || '');
        const matchingDocs = dList.filter((d) => d.hospital_code === initH);
        setDoctorCode(presetDoctor?.doctor_code || matchingDocs[0]?.doctor_code || '');
      })
      .catch((err) => setError(err.message));
  }, [visible, activeNode, presetDoctor, presetPatient]);

  const targetDoctors = useMemo(
    () => doctors.filter((d) => d.hospital_code === targetHospital),
    [doctors, targetHospital]
  );

  useEffect(() => {
    if (!targetDoctors.length) return;
    if (!targetDoctors.some((d) => d.doctor_code === doctorCode)) {
      setDoctorCode(targetDoctors[0].doctor_code);
    }
  }, [targetDoctors, doctorCode]);

  useEffect(() => {
    if (!visible || !doctorCode || !/^\d{4}-\d{2}-\d{2}$/.test(dateStr.trim())) return;
    api
      .getDoctorSlots(targetHospital, doctorCode, dateStr.trim())
      .then((res) => {
        const list = res.slots || [];
        setSlots(list);
        const firstOpen = list.find((s) => s.available);
        if (firstOpen) setSelectedTime(firstOpen.time);
      })
      .catch(() => setSlots([]));
  }, [visible, targetHospital, doctorCode, dateStr]);

  const isCross = targetHospital !== activeNode;
  const targetHospObj = HOSPITALS[targetHospital] || HOSPITALS.H1;

  const handleSave = async () => {
    if (!patientId || !doctorCode || !reason.trim()) {
      setError('Please select a patient, doctor, and enter a reason for the visit.');
      return;
    }
    setError('');
    setSaving(true);
    try {
      const pat = patients.find((p) => p.global_health_id === patientId);
      const created = await api.createAppointment(
        {
          hospital_code: targetHospital,
          origin_hospital: activeNode,
          global_health_id: patientId,
          patient_name: pat?.full_name,
          doctor_code: doctorCode,
          appointment_date: dateStr.trim(),
          appointment_time: selectedTime,
          visit_type: visitType,
          status: 'Scheduled',
          reason: reason.trim(),
          notes: notes.trim(),
        },
        actor
      );
      onToast(`Booked ${created.appointment_code} at ${targetHospObj.name}!`, 'success');
      onClose();
      onBooked?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <ModalSheet
      visible={visible}
      title="Book Medical Appointment"
      subtitle={`Origin terminal: ${HOSPITALS[activeNode]?.name} (${activeNode})`}
      onClose={onClose}
      width={620}
      footer={
        <>
          <ActionButton label="Cancel" variant="secondary" onPress={onClose} />
          <ActionButton label="Confirm & Book Slot" icon="checkmark-circle-outline" variant="primary" loading={saving} onPress={handleSave} />
        </>
      }
    >
      {error ? <Banner kind="danger" message={error} /> : null}

      <FormField label="Target Hospital Database">
        <View style={styles.hospRow}>
          {NODE_ORDER.map((code) => {
            const h = HOSPITALS[code];
            const active = targetHospital === code;
            return (
              <TouchableOpacity
                key={code}
                activeOpacity={0.82}
                onPress={() => setTargetHospital(code)}
                style={[styles.hospBtn, active && { backgroundColor: h.light, borderColor: h.color }]}
              >
                <Text style={[styles.hospCode, { color: h.color }]}>{code}</Text>
                <Text style={[styles.hospName, active && { color: COLORS.text }]} numberOfLines={1}>{h.shortName}</Text>
              </TouchableOpacity>
            );
          })}
        </View>
      </FormField>

      <Banner
        kind={isCross ? 'warning' : 'info'}
        message={
          isCross
            ? `Cross-Hospital Booking: Writing directly from ${activeNode} into ${targetHospital} (${targetHospObj.db})`
            : `Local Booking: Writing into ${targetHospObj.name} (${targetHospObj.db})`
        }
      />

      <FormField label="Select Patient (Any Hospital — Global Health ID)">
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }}>
          {patients.map((p) => {
            const active = p.global_health_id === patientId;
            return (
              <TouchableOpacity
                key={p.global_health_id}
                onPress={() => setPatientId(p.global_health_id)}
                style={[styles.selCard, active && styles.selCardActive]}
              >
                <Text style={[styles.selTitle, active && { color: COLORS.primaryDark }]}>{p.full_name}</Text>
                <Text style={styles.selSub}>{p.global_health_id} • {p.home_hospital}</Text>
              </TouchableOpacity>
            );
          })}
        </ScrollView>
      </FormField>

      <FormField label={`Doctor at ${targetHospObj.name}`}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }}>
          {targetDoctors.map((d) => {
            const active = d.doctor_code === doctorCode;
            return (
              <TouchableOpacity
                key={d.doctor_code}
                onPress={() => setDoctorCode(d.doctor_code)}
                style={[styles.selCard, active && { backgroundColor: targetHospObj.light, borderColor: targetHospObj.color }]}
              >
                <Text style={[styles.selTitle, active && { color: targetHospObj.color }]}>{d.full_name}</Text>
                <Text style={styles.selSub}>{d.department} • {formatPKR(d.consultation_fee)}</Text>
              </TouchableOpacity>
            );
          })}
        </ScrollView>
      </FormField>

      <View style={{ flexDirection: 'row', gap: 12, flexWrap: 'wrap' }}>
        <FormField label="Date (YYYY-MM-DD)" style={{ flex: 1, minWidth: 180 }}>
          <StyledInput value={dateStr} onChangeText={setDateStr} placeholder="2026-12-27" />
        </FormField>
        <FormField label="Visit Type" style={{ flex: 1.4, minWidth: 240 }}>
          <FilterChips options={VISIT_TYPES} selected={visitType} onSelect={setVisitType} />
        </FormField>
      </View>

      <FormField label="Live Time Slot Availability">
        <View style={styles.slotGrid}>
          {slots.map((s) => {
            const active = selectedTime === s.time && s.available;
            return (
              <TouchableOpacity
                key={s.time}
                disabled={!s.available}
                onPress={() => setSelectedTime(s.time)}
                style={[
                  styles.slotChip,
                  !s.available && styles.slotBooked,
                  active && styles.slotActive,
                ]}
              >
                <Text
                  style={[
                    styles.slotText,
                    !s.available && styles.slotBookedText,
                    active && { color: '#FFFFFF' },
                  ]}
                >
                  {s.time} {!s.available ? '✕' : ''}
                </Text>
              </TouchableOpacity>
            );
          })}
        </View>
      </FormField>

      <FormField label="Reason for Visit *">
        <StyledInput value={reason} onChangeText={setReason} placeholder="e.g., Cardiology ECG follow-up" />
      </FormField>

      <FormField label="Clinical Notes (Optional)">
        <StyledInput value={notes} onChangeText={setNotes} multiline placeholder="Additional symptoms or referral details..." />
      </FormField>
    </ModalSheet>
  );
}

const styles = StyleSheet.create({
  hospRow: { flexDirection: 'row', gap: 8 },
  hospBtn: { flex: 1, borderWidth: 1.5, borderColor: COLORS.borderStrong, borderRadius: 11, paddingVertical: 9, paddingHorizontal: 8, alignItems: 'center', backgroundColor: '#F8FAFC' },
  hospCode: { fontSize: 11, fontWeight: '800' },
  hospName: { fontSize: 11.5, fontWeight: '700', color: COLORS.textSecondary, marginTop: 2 },
  selCard: { paddingHorizontal: 13, paddingVertical: 9, borderRadius: 11, borderWidth: 1.5, borderColor: COLORS.borderStrong, backgroundColor: '#FFFFFF', minWidth: 155 },
  selCardActive: { borderColor: COLORS.primary, backgroundColor: COLORS.primaryLight },
  selTitle: { fontSize: 12.5, fontWeight: '800', color: COLORS.text },
  selSub: { fontSize: 10.5, color: COLORS.textSecondary, marginTop: 2 },
  slotGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 7 },
  slotChip: { paddingHorizontal: 12, paddingVertical: 7, borderRadius: 9, borderWidth: 1, borderColor: '#A7F3D0', backgroundColor: '#ECFDF5' },
  slotActive: { backgroundColor: COLORS.primary, borderColor: COLORS.primary },
  slotBooked: { backgroundColor: '#F1F5F9', borderColor: '#E2E8F0', opacity: 0.65 },
  slotText: { fontSize: 12, fontWeight: '700', color: '#047857' },
  slotBookedText: { color: '#94A3B8', textDecorationLine: 'line-through' },
});
