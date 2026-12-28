import React from 'react';
import {
  ActivityIndicator,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { COLORS, HOSPITALS, SHADOW, SHADOW_LG, STATUS_STYLES } from '../theme';

export function Card({ children, style, accentColor }) {
  return (
    <View style={[styles.card, SHADOW, style]}>
      {accentColor ? <View style={[styles.cardTopStripe, { backgroundColor: accentColor }]} /> : null}
      {children}
    </View>
  );
}

export function SectionTitle({ title, subtitle, right }) {
  return (
    <View style={styles.sectionHeader}>
      <View style={{ flex: 1, paddingRight: 12 }}>
        <Text style={styles.sectionTitle}>{title}</Text>
        {subtitle ? <Text style={styles.sectionSubtitle}>{subtitle}</Text> : null}
      </View>
      {right ? <View style={styles.sectionRight}>{right}</View> : null}
    </View>
  );
}

export function Badge({ label, fg = COLORS.primary, bg = COLORS.primaryLight, dot, icon, style }) {
  return (
    <View style={[styles.badge, { backgroundColor: bg }, style]}>
      {dot ? <View style={[styles.badgeDot, { backgroundColor: dot }]} /> : null}
      {icon ? <Ionicons name={icon} size={11} color={fg} style={{ marginRight: 4 }} /> : null}
      <Text style={[styles.badgeText, { color: fg }]}>{label}</Text>
    </View>
  );
}

export function StatusBadge({ status }) {
  const s = STATUS_STYLES[status] || { fg: COLORS.textSecondary, bg: '#F1F5F9', dot: COLORS.textMuted };
  return <Badge label={status} fg={s.fg} bg={s.bg} dot={s.dot} />;
}

export function HospitalPill({ code, label, compact }) {
  const h = HOSPITALS[code] || { color: COLORS.primary, light: COLORS.primaryLight, shortName: code };
  return (
    <Badge
      label={label || (compact ? code : `${code} • ${h.shortName}`)}
      fg={h.color}
      bg={h.light}
      dot={h.color}
    />
  );
}

export function ActionButton({
  label,
  onPress,
  icon,
  variant = 'primary',
  size = 'md',
  disabled = false,
  loading = false,
  style,
}) {
  const palette = {
    primary: { bg: COLORS.primary, fg: '#FFFFFF', border: COLORS.primary },
    dark: { bg: COLORS.sidebar, fg: '#FFFFFF', border: COLORS.sidebar },
    secondary: { bg: '#F1F5F9', fg: COLORS.text, border: COLORS.border },
    outline: { bg: '#FFFFFF', fg: COLORS.primary, border: COLORS.primary },
    success: { bg: COLORS.success, fg: '#FFFFFF', border: COLORS.success },
    softSuccess: { bg: COLORS.successLight, fg: '#15803D', border: '#86EFAC' },
    softWarning: { bg: COLORS.warningLight, fg: '#B45309', border: '#FCD34D' },
    softDanger: { bg: COLORS.dangerLight, fg: '#B91C1C', border: '#FCA5A5' },
    danger: { bg: COLORS.danger, fg: '#FFFFFF', border: COLORS.danger },
    white: { bg: '#FFFFFF', fg: COLORS.sidebar, border: '#FFFFFF' },
    glass: { bg: 'rgba(255,255,255,0.14)', fg: '#FFFFFF', border: 'rgba(255,255,255,0.22)' },
  }[variant] || { bg: COLORS.primary, fg: '#FFFFFF', border: COLORS.primary };

  const pad = size === 'sm' ? { paddingVertical: 6, paddingHorizontal: 10 } : size === 'lg' ? { paddingVertical: 13, paddingHorizontal: 20 } : { paddingVertical: 9, paddingHorizontal: 14 };
  const fontSize = size === 'sm' ? 12 : size === 'lg' ? 15 : 13;

  return (
    <TouchableOpacity
      activeOpacity={0.82}
      disabled={disabled || loading}
      onPress={onPress}
      style={[
        styles.btn,
        pad,
        { backgroundColor: palette.bg, borderColor: palette.border, opacity: disabled ? 0.55 : 1 },
        style,
      ]}
    >
      {loading ? (
        <ActivityIndicator size="small" color={palette.fg} style={{ marginRight: label ? 6 : 0 }} />
      ) : icon ? (
        <Ionicons name={icon} size={fontSize + 2} color={palette.fg} style={{ marginRight: label ? 6 : 0 }} />
      ) : null}
      {label ? <Text style={[styles.btnText, { color: palette.fg, fontSize }]}>{label}</Text> : null}
    </TouchableOpacity>
  );
}

export function KpiCard({ title, value, subtitle, icon, color = COLORS.primary, light = COLORS.primaryLight, style }) {
  return (
    <Card style={[styles.kpiCard, style]} accentColor={color}>
      <View style={styles.kpiInner}>
        <View style={styles.kpiTop}>
          <Text style={styles.kpiTitle} numberOfLines={1}>{title.toUpperCase()}</Text>
          <View style={[styles.kpiIconCircle, { backgroundColor: light }]}>
            <Ionicons name={icon} size={17} color={color} />
          </View>
        </View>
        <Text style={styles.kpiValue}>{value}</Text>
        <Text style={styles.kpiSub} numberOfLines={1}>{subtitle}</Text>
      </View>
    </Card>
  );
}

export function SearchBar({ value, onChangeText, placeholder = 'Search...', onSubmit, style }) {
  return (
    <View style={[styles.searchBox, style]}>
      <Ionicons name="search-outline" size={16} color={COLORS.textMuted} style={{ marginRight: 8 }} />
      <TextInput
        value={value}
        onChangeText={onChangeText}
        onSubmitEditing={onSubmit}
        placeholder={placeholder}
        placeholderTextColor={COLORS.textMuted}
        style={styles.searchInput}
        returnKeyType="search"
      />
      {value ? (
        <TouchableOpacity onPress={() => onChangeText('')}>
          <Ionicons name="close-circle" size={16} color={COLORS.textMuted} />
        </TouchableOpacity>
      ) : null}
    </View>
  );
}

export function FilterChips({ options, selected, onSelect, accentColor = COLORS.primary, style }) {
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={[styles.chipsRow, style]}>
      {options.map((opt) => {
        const key = typeof opt === 'string' ? opt : opt.value;
        const label = typeof opt === 'string' ? opt : opt.label;
        const active = selected === key;
        const chipAccent = (typeof opt === 'object' && opt.color) || accentColor;
        return (
          <TouchableOpacity
            key={key}
            activeOpacity={0.8}
            onPress={() => onSelect(key)}
            style={[
              styles.chip,
              active && { backgroundColor: chipAccent, borderColor: chipAccent },
            ]}
          >
            <Text style={[styles.chipText, active && { color: '#FFFFFF' }]}>{label}</Text>
          </TouchableOpacity>
        );
      })}
    </ScrollView>
  );
}

export function FormField({ label, children, style }) {
  return (
    <View style={[styles.formField, style]}>
      <Text style={styles.formLabel}>{label}</Text>
      {children}
    </View>
  );
}

export function StyledInput(props) {
  return (
    <TextInput
      placeholderTextColor={COLORS.textMuted}
      {...props}
      style={[styles.input, props.multiline && { height: 78, textAlignVertical: 'top', paddingTop: 10 }, props.style]}
    />
  );
}

export function ModalSheet({ visible, title, subtitle, onClose, width = 560, children, footer }) {
  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <Pressable style={styles.modalBackdrop} onPress={onClose}>
        <Pressable style={[styles.modalCard, SHADOW_LG, { maxWidth: width }]} onPress={(e) => e.stopPropagation()}>
          <View style={styles.modalHeader}>
            <View style={{ flex: 1 }}>
              <Text style={styles.modalTitle}>{title}</Text>
              {subtitle ? <Text style={styles.modalSubtitle}>{subtitle}</Text> : null}
            </View>
            <TouchableOpacity onPress={onClose} style={styles.modalCloseBtn}>
              <Ionicons name="close" size={20} color={COLORS.textSecondary} />
            </TouchableOpacity>
          </View>
          <ScrollView style={styles.modalBody} contentContainerStyle={{ paddingBottom: 14 }}>
            {children}
          </ScrollView>
          {footer ? <View style={styles.modalFooter}>{footer}</View> : null}
        </Pressable>
      </Pressable>
    </Modal>
  );
}

export function Banner({ message, kind = 'info', style }) {
  const map = {
    info: { bg: '#F0F9FF', fg: '#075985', border: '#0EA5E9', icon: 'information-circle' },
    warning: { bg: '#FFFBEB', fg: '#92400E', border: '#F59E0B', icon: 'warning' },
    danger: { bg: '#FEF2F2', fg: '#991B1B', border: '#EF4444', icon: 'alert-circle' },
    success: { bg: '#ECFDF5', fg: '#065F46', border: '#10B981', icon: 'checkmark-circle' },
  }[kind] || { bg: '#F0F9FF', fg: '#075985', border: '#0EA5E9', icon: 'information-circle' };

  return (
    <View style={[styles.banner, { backgroundColor: map.bg, borderColor: map.border }, style]}>
      <Ionicons name={map.icon} size={18} color={map.border} style={{ marginRight: 8 }} />
      <Text style={[styles.bannerText, { color: map.fg }]}>{message}</Text>
    </View>
  );
}

export function ToastBanner({ toast, onDismiss }) {
  if (!toast) return null;
  const map = {
    success: { bg: '#065F46', icon: 'checkmark-circle', accent: '#34D399' },
    error: { bg: '#991B1B', icon: 'close-circle', accent: '#FCA5A5' },
    warning: { bg: '#92400E', icon: 'warning', accent: '#FCD34D' },
    info: { bg: '#0F172A', icon: 'information-circle', accent: '#38BDF8' },
  }[toast.kind] || { bg: '#0F172A', icon: 'information-circle', accent: '#38BDF8' };

  return (
    <View style={[styles.toast, SHADOW_LG, { backgroundColor: map.bg }]}>
      <Ionicons name={map.icon} size={19} color={map.accent} style={{ marginRight: 9 }} />
      <Text style={styles.toastText} numberOfLines={2}>{toast.message}</Text>
      <TouchableOpacity onPress={onDismiss} style={{ marginLeft: 10 }}>
        <Ionicons name="close" size={16} color="#CBD5E1" />
      </TouchableOpacity>
    </View>
  );
}

export function EmptyState({ icon = 'folder-open-outline', title, subtitle }) {
  return (
    <View style={styles.empty}>
      <Ionicons name={icon} size={36} color={COLORS.textMuted} />
      <Text style={styles.emptyTitle}>{title}</Text>
      {subtitle ? <Text style={styles.emptySub}>{subtitle}</Text> : null}
    </View>
  );
}

export function LoadingState({ text = 'Syncing across hospital databases...' }) {
  return (
    <View style={styles.loading}>
      <ActivityIndicator size="large" color={COLORS.primary} />
      <Text style={styles.loadingText}>{text}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: COLORS.card,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: COLORS.border,
    overflow: 'hidden',
  },
  cardTopStripe: {
    height: 3.5,
    width: '100%',
  },
  sectionHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 14,
    flexWrap: 'wrap',
    gap: 8,
  },
  sectionTitle: {
    fontSize: 21,
    fontWeight: '800',
    color: COLORS.text,
    letterSpacing: -0.3,
  },
  sectionSubtitle: {
    fontSize: 13,
    color: COLORS.textSecondary,
    marginTop: 2,
  },
  sectionRight: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    flexWrap: 'wrap',
  },
  badge: {
    flexDirection: 'row',
    alignItems: 'center',
    alignSelf: 'flex-start',
    paddingHorizontal: 9,
    paddingVertical: 4,
    borderRadius: 999,
  },
  badgeDot: {
    width: 6,
    height: 6,
    borderRadius: 3,
    marginRight: 5,
  },
  badgeText: {
    fontSize: 11,
    fontWeight: '700',
  },
  btn: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    borderRadius: 10,
    borderWidth: 1,
  },
  btnText: {
    fontWeight: '700',
  },
  kpiCard: {
    flex: 1,
    minWidth: 170,
  },
  kpiInner: {
    padding: 15,
  },
  kpiTop: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 6,
  },
  kpiTitle: {
    fontSize: 10,
    fontWeight: '800',
    color: COLORS.textMuted,
    letterSpacing: 0.7,
    flex: 1,
  },
  kpiIconCircle: {
    width: 34,
    height: 34,
    borderRadius: 17,
    alignItems: 'center',
    justifyContent: 'center',
  },
  kpiValue: {
    fontSize: 26,
    fontWeight: '800',
    color: COLORS.text,
    letterSpacing: -0.5,
  },
  kpiSub: {
    fontSize: 11.5,
    color: COLORS.textSecondary,
    marginTop: 3,
  },
  searchBox: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: COLORS.borderStrong,
    borderRadius: 10,
    paddingHorizontal: 12,
    height: 40,
    minWidth: 200,
  },
  searchInput: {
    flex: 1,
    fontSize: 13,
    color: COLORS.text,
    paddingVertical: 0,
  },
  chipsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    paddingVertical: 2,
  },
  chip: {
    paddingHorizontal: 13,
    paddingVertical: 7,
    borderRadius: 999,
    borderWidth: 1,
    borderColor: COLORS.borderStrong,
    backgroundColor: '#FFFFFF',
  },
  chipText: {
    fontSize: 12,
    fontWeight: '700',
    color: COLORS.textSecondary,
  },
  formField: {
    marginBottom: 12,
  },
  formLabel: {
    fontSize: 11,
    fontWeight: '800',
    color: COLORS.textSecondary,
    letterSpacing: 0.5,
    marginBottom: 5,
    textTransform: 'uppercase',
  },
  input: {
    borderWidth: 1,
    borderColor: COLORS.borderStrong,
    borderRadius: 10,
    paddingHorizontal: 12,
    height: 42,
    fontSize: 13.5,
    color: COLORS.text,
    backgroundColor: '#FFFFFF',
  },
  modalBackdrop: {
    flex: 1,
    backgroundColor: 'rgba(11, 18, 32, 0.58)',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 18,
  },
  modalCard: {
    width: '100%',
    maxHeight: '90%',
    backgroundColor: '#FFFFFF',
    borderRadius: 18,
    overflow: 'hidden',
  },
  modalHeader: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    paddingHorizontal: 22,
    paddingTop: 18,
    paddingBottom: 12,
    borderBottomWidth: 1,
    borderBottomColor: COLORS.border,
  },
  modalTitle: {
    fontSize: 18,
    fontWeight: '800',
    color: COLORS.text,
  },
  modalSubtitle: {
    fontSize: 12.5,
    color: COLORS.textSecondary,
    marginTop: 2,
  },
  modalCloseBtn: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#F1F5F9',
    alignItems: 'center',
    justifyContent: 'center',
  },
  modalBody: {
    paddingHorizontal: 22,
    paddingTop: 14,
  },
  modalFooter: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    gap: 10,
    paddingHorizontal: 22,
    paddingVertical: 14,
    borderTopWidth: 1,
    borderTopColor: COLORS.border,
    backgroundColor: COLORS.cardAlt,
  },
  banner: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 12,
    borderWidth: 1,
    marginBottom: 12,
  },
  bannerText: {
    flex: 1,
    fontSize: 12.5,
    fontWeight: '600',
    lineHeight: 18,
  },
  toast: {
    position: 'absolute',
    right: 20,
    bottom: 22,
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderRadius: 12,
    maxWidth: 420,
    zIndex: 9999,
  },
  toastText: {
    color: '#FFFFFF',
    fontSize: 13,
    fontWeight: '600',
    flexShrink: 1,
  },
  empty: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 42,
    paddingHorizontal: 16,
  },
  emptyTitle: {
    fontSize: 15,
    fontWeight: '700',
    color: COLORS.textSecondary,
    marginTop: 10,
  },
  emptySub: {
    fontSize: 12.5,
    color: COLORS.textMuted,
    marginTop: 4,
    textAlign: 'center',
  },
  loading: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 60,
  },
  loadingText: {
    marginTop: 12,
    fontSize: 13,
    color: COLORS.textSecondary,
    fontWeight: '600',
  },
});
