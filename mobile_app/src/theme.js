import { Platform } from 'react-native';

export const COLORS = {
  sidebar: '#0B1220',
  sidebarSurface: '#131D31',
  sidebarHover: '#1A2742',
  sidebarBorder: '#1E2D4A',
  sidebarText: '#CBD5E1',
  sidebarMuted: '#64748B',

  bg: '#F3F6FB',
  card: '#FFFFFF',
  cardAlt: '#F8FAFC',
  border: '#E5EAF2',
  borderStrong: '#CBD5E1',

  text: '#0F172A',
  textSecondary: '#475569',
  textMuted: '#94A3B8',

  primary: '#0284C7',
  primaryDark: '#0369A1',
  primaryLight: '#E0F2FE',

  emerald: '#059669',
  emeraldLight: '#D1FAE5',

  violet: '#6D28D9',
  violetLight: '#EDE9FE',

  success: '#16A34A',
  successLight: '#DCFCE7',

  warning: '#D97706',
  warningLight: '#FEF3C7',

  danger: '#DC2626',
  dangerLight: '#FEE2E2',

  amber: '#B45309',
  amberBg: '#FFFBEB',
  amberBorder: '#F59E0B',

  indigo: '#4338CA',
  indigoLight: '#EEF2FF',
};

export const HOSPITALS = {
  H1: {
    code: 'H1',
    name: 'Aziz Fatima Hospital',
    shortName: 'Aziz Fatima',
    city: 'Faisalabad',
    db: 'hospital_aziz_fatima',
    port: 5433,
    apiPort: 5001,
    color: '#0284C7',
    light: '#E0F2FE',
    demoUser: 'h1_admin',
  },
  H2: {
    code: 'H2',
    name: 'Faisal Hospital',
    shortName: 'Faisal Hospital',
    city: 'Faisalabad',
    db: 'hospital_faisal',
    port: 5434,
    apiPort: 5002,
    color: '#059669',
    light: '#D1FAE5',
    demoUser: 'h2_admin',
  },
  H3: {
    code: 'H3',
    name: 'Shaukat Khanum Hospital',
    shortName: 'Shaukat Khanum',
    city: 'Lahore',
    db: 'hospital_shaukat_khanum',
    port: 5435,
    apiPort: 5003,
    color: '#6D28D9',
    light: '#EDE9FE',
    demoUser: 'h3_admin',
  },
};

export const NODE_ORDER = ['H1', 'H2', 'H3'];

export const STATUS_STYLES = {
  Confirmed: { fg: '#15803D', bg: '#DCFCE7', dot: '#16A34A' },
  Completed: { fg: '#0369A1', bg: '#E0F2FE', dot: '#0284C7' },
  Scheduled: { fg: '#4338CA', bg: '#EEF2FF', dot: '#6366F1' },
  Cancelled: { fg: '#B91C1C', bg: '#FEE2E2', dot: '#DC2626' },
  'No-Show': { fg: '#B45309', bg: '#FEF3C7', dot: '#D97706' },
  Pending: { fg: '#B45309', bg: '#FEF3C7', dot: '#D97706' },
  Accepted: { fg: '#047857', bg: '#D1FAE5', dot: '#059669' },
  Declined: { fg: '#B91C1C', bg: '#FEE2E2', dot: '#DC2626' },
  Available: { fg: '#15803D', bg: '#DCFCE7', dot: '#16A34A' },
  Busy: { fg: '#B45309', bg: '#FEF3C7', dot: '#D97706' },
  'On Leave': { fg: '#475569', bg: '#F1F5F9', dot: '#94A3B8' },
  Online: { fg: '#15803D', bg: '#DCFCE7', dot: '#16A34A' },
  Offline: { fg: '#B91C1C', bg: '#FEE2E2', dot: '#DC2626' },
  Routine: { fg: '#0369A1', bg: '#E0F2FE', dot: '#0284C7' },
  Urgent: { fg: '#B45309', bg: '#FEF3C7', dot: '#D97706' },
  Emergency: { fg: '#B91C1C', bg: '#FEE2E2', dot: '#DC2626' },
};

export const SHADOW = Platform.select({
  web: {
    boxShadow: '0 4px 16px rgba(15, 23, 42, 0.05), 0 1px 3px rgba(15, 23, 42, 0.04)',
  },
  default: {
    shadowColor: '#0F172A',
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.07,
    shadowRadius: 8,
    elevation: 3,
  },
});

export const SHADOW_LG = Platform.select({
  web: {
    boxShadow: '0 18px 44px rgba(15, 23, 42, 0.14), 0 2px 8px rgba(15, 23, 42, 0.06)',
  },
  default: {
    shadowColor: '#0F172A',
    shadowOffset: { width: 0, height: 8 },
    shadowOpacity: 0.16,
    shadowRadius: 18,
    elevation: 8,
  },
});

export const DEPARTMENTS = [
  'Cardiology', 'Oncology', 'Neurology', 'Orthopedics', 'Pediatrics',
  'Internal Medicine', 'Dermatology', 'Radiology', 'Emergency', 'ENT',
];

export const APPOINTMENT_STATUSES = ['Scheduled', 'Confirmed', 'Completed', 'Cancelled', 'No-Show'];
export const VISIT_TYPES = ['Consultation', 'Follow-Up', 'Emergency', 'Telehealth'];
export const REFERRAL_PRIORITIES = ['Routine', 'Urgent', 'Emergency'];
export const BLOOD_GROUPS = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'];

export function formatPKR(val) {
  const num = Number(val || 0);
  return `Rs. ${num.toLocaleString('en-PK', { maximumFractionDigits: 0 })}`;
}
