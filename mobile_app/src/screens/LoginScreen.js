import React, { useState } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  useWindowDimensions,
  View,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { api, getBaseUrl, setBaseUrl } from '../api';
import { COLORS, HOSPITALS, NODE_ORDER, SHADOW_LG } from '../theme';
import { ActionButton, Banner, FormField, StyledInput } from '../components/UI';

export default function LoginScreen({ onSuccess, dbEngine }) {
  const { width } = useWindowDimensions();
  const isWide = width >= 920;

  const [selectedNode, setSelectedNode] = useState('H1');
  const [username, setUsername] = useState('h1_admin');
  const [password, setPassword] = useState('admin123');
  const [showPw, setShowPw] = useState(false);
  const [apiUrl, setApiUrl] = useState(getBaseUrl());
  const [showSettings, setShowSettings] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleLogin = async (forcedNode, forcedUser) => {
    const node = forcedNode || selectedNode;
    const uname = (forcedUser || username).trim();
    if (!uname || !password) {
      setError('Please enter both username and password.');
      return;
    }
    setError('');
    setLoading(true);
    try {
      setBaseUrl(apiUrl.trim());
      const res = await api.login(uname, password, node);
      onSuccess(res.user, node);
    } catch (err) {
      setError(err.message || 'Sign in failed.');
    } finally {
      setLoading(false);
    }
  };

  const quickLogin = (nodeCode, uname) => {
    setSelectedNode(nodeCode);
    setUsername(uname);
    setPassword('admin123');
    handleLogin(nodeCode, uname);
  };

  const heroPanel = (
    <View style={[styles.hero, isWide && { width: 470, minHeight: '100%' }]}>
      <View style={styles.brandRow}>
        <View style={styles.logoBox}>
          <Ionicons name="add" size={26} color="#FFFFFF" />
        </View>
        <Text style={styles.brandText}>MedNet</Text>
        <View style={styles.regionPill}>
          <Text style={styles.regionPillText}>PAKISTAN</Text>
        </View>
      </View>

      <View style={styles.pulseRow}>
        <View style={[styles.pulseLine, { flex: 2 }]} />
        <Ionicons name="pulse" size={30} color="#38BDF8" style={{ marginHorizontal: 8 }} />
        <View style={[styles.pulseDot]} />
        <View style={[styles.pulseLine, { flex: 3 }]} />
      </View>

      <Text style={styles.heroTitle}>Distributed Medical{'\n'}Appointment System</Text>
      <Text style={styles.heroSub}>
        Unified healthcare platform connecting 3 independent hospital databases with real-time cross-hospital data sharing, remote booking, and instant patient referrals.
      </Text>

      <Text style={styles.nodesLabel}>CONNECTED HOSPITAL DATABASES</Text>
      <View style={{ gap: 10 }}>
        {NODE_ORDER.map((code) => {
          const h = HOSPITALS[code];
          const active = selectedNode === code;
          return (
            <TouchableOpacity
              key={code}
              activeOpacity={0.85}
              onPress={() => {
                setSelectedNode(code);
                setUsername(h.demoUser);
              }}
              style={[
                styles.heroNodeCard,
                active && { borderColor: h.color, backgroundColor: '#16243D' },
              ]}
            >
              <View style={[styles.heroNodeStripe, { backgroundColor: h.color }]} />
              <View style={{ flex: 1, paddingVertical: 11, paddingHorizontal: 14 }}>
                <View style={styles.heroNodeTop}>
                  <Text style={styles.heroNodeName}>{h.name}</Text>
                  <View style={styles.cityPill}>
                    <Text style={styles.cityPillText}>{h.city.toUpperCase()}</Text>
                  </View>
                </View>
                <Text style={styles.heroNodeMeta}>
                  Node {code}  •  DB: {h.db}  •  Port {h.port}
                </Text>
              </View>
            </TouchableOpacity>
          );
        })}
      </View>

      <View style={styles.engineBadge}>
        <View style={[styles.engineDot, { backgroundColor: dbEngine === 'postgresql' ? '#34D399' : '#38BDF8' }]} />
        <Text style={styles.engineText}>
          {dbEngine === 'postgresql'
            ? 'POSTGRESQL ENGINE — 3 Distributed DBs'
            : 'REACT NATIVE + PYTHON API • 3 Hospital DBs'}
        </Text>
      </View>
    </View>
  );

  const formPanel = (
    <View style={styles.formOuter}>
      <View style={[styles.formCard, SHADOW_LG]}>
        <View style={styles.formHeaderRow}>
          <View style={{ flex: 1 }}>
            <Text style={styles.formTitle}>Welcome back</Text>
            <Text style={styles.formSub}>Select your hospital terminal and sign in to continue.</Text>
          </View>
          <TouchableOpacity
            onPress={() => setShowSettings((v) => !v)}
            style={styles.settingsBtn}
          >
            <Ionicons name="server-outline" size={18} color={COLORS.textSecondary} />
          </TouchableOpacity>
        </View>

        {showSettings ? (
          <View style={styles.settingsBox}>
            <FormField label="Python Backend API URL" style={{ marginBottom: 4 }}>
              <StyledInput value={apiUrl} onChangeText={setApiUrl} autoCapitalize="none" />
            </FormField>
            <Text style={styles.settingsHint}>
              Use http://127.0.0.1:5000 on Web/iOS, http://10.0.2.2:5000 on Android Emulator, or your PC LAN IP on a phone.
            </Text>
          </View>
        ) : null}

        <Text style={styles.terminalLabel}>ACTIVE HOSPITAL TERMINAL</Text>
        <View style={styles.terminalGrid}>
          {NODE_ORDER.map((code) => {
            const h = HOSPITALS[code];
            const active = selectedNode === code;
            return (
              <TouchableOpacity
                key={code}
                activeOpacity={0.85}
                onPress={() => {
                  setSelectedNode(code);
                  setUsername(h.demoUser);
                }}
                style={[
                  styles.terminalChip,
                  active && { backgroundColor: h.light, borderColor: h.color },
                ]}
              >
                <Text style={[styles.terminalCode, { color: h.color }]}>{code}</Text>
                <Text style={[styles.terminalName, active && { color: COLORS.text }]} numberOfLines={1}>
                  {h.shortName}
                </Text>
              </TouchableOpacity>
            );
          })}
        </View>

        <FormField label="Username">
          <StyledInput
            value={username}
            onChangeText={setUsername}
            autoCapitalize="none"
            placeholder="h1_admin"
          />
        </FormField>

        <FormField label="Password">
          <View style={styles.pwWrap}>
            <StyledInput
              value={password}
              onChangeText={setPassword}
              secureTextEntry={!showPw}
              placeholder="Enter password"
              style={{ flex: 1 }}
              onSubmitEditing={() => handleLogin()}
            />
            <TouchableOpacity onPress={() => setShowPw((v) => !v)} style={styles.eyeBtn}>
              <Ionicons name={showPw ? 'eye-off-outline' : 'eye-outline'} size={20} color={COLORS.textSecondary} />
            </TouchableOpacity>
          </View>
        </FormField>

        {error ? <Banner message={error} kind="danger" /> : null}

        <ActionButton
          label="Sign In to Hospital Terminal"
          icon="arrow-forward"
          variant="primary"
          size="lg"
          loading={loading}
          onPress={() => handleLogin()}
          style={{ width: '100%', marginTop: 4 }}
        />

        <View style={styles.divider} />

        <Text style={styles.quickTitle}>ONE-CLICK DEMO ACCESS  •  PASSWORD: admin123</Text>
        <View style={styles.quickRow}>
          {NODE_ORDER.map((code) => {
            const h = HOSPITALS[code];
            return (
              <TouchableOpacity
                key={code}
                activeOpacity={0.82}
                onPress={() => quickLogin(code, h.demoUser)}
                style={[styles.quickCard, { borderColor: h.color }]}
              >
                <Text style={[styles.quickCode, { color: h.color }]}>{code}</Text>
                <Text style={styles.quickName} numberOfLines={1}>{h.shortName}</Text>
              </TouchableOpacity>
            );
          })}
        </View>

        <ActionButton
          label="Enter as Network Super Admin (All 3 Hospitals)"
          icon="shield-checkmark-outline"
          variant="secondary"
          onPress={() => quickLogin('H1', 'net_admin')}
          style={{ width: '100%', marginTop: 10 }}
        />
      </View>
    </View>
  );

  return (
    <KeyboardAvoidingView style={{ flex: 1, backgroundColor: COLORS.bg }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <ScrollView contentContainerStyle={[styles.root, isWide && { flexDirection: 'row', alignItems: 'stretch' }]}>
        {heroPanel}
        {formPanel}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  root: { flexGrow: 1, backgroundColor: COLORS.bg },
  hero: { backgroundColor: COLORS.sidebar, paddingHorizontal: 36, paddingVertical: 38, justifyContent: 'space-between' },
  brandRow: { flexDirection: 'row', alignItems: 'center' },
  logoBox: { width: 42, height: 42, borderRadius: 12, backgroundColor: COLORS.primary, alignItems: 'center', justifyContent: 'center' },
  brandText: { color: '#FFFFFF', fontSize: 25, fontWeight: '800', marginLeft: 12, letterSpacing: -0.4 },
  regionPill: { backgroundColor: '#1E293B', paddingHorizontal: 8, paddingVertical: 3, borderRadius: 6, marginLeft: 10 },
  regionPillText: { color: '#38BDF8', fontSize: 9.5, fontWeight: '800', letterSpacing: 0.8 },
  pulseRow: { flexDirection: 'row', alignItems: 'center', marginTop: 22, marginBottom: 12 },
  pulseLine: { height: 2, backgroundColor: 'rgba(56,189,248,0.35)' },
  pulseDot: { width: 8, height: 8, borderRadius: 4, backgroundColor: '#10B981', marginRight: 6 },
  heroTitle: { color: '#FFFFFF', fontSize: 26, fontWeight: '800', lineHeight: 33, letterSpacing: -0.4 },
  heroSub: { color: COLORS.sidebarText, fontSize: 13.5, lineHeight: 20, marginTop: 10, marginBottom: 24 },
  nodesLabel: { color: COLORS.sidebarMuted, fontSize: 10, fontWeight: '800', letterSpacing: 0.8, marginBottom: 10 },
  heroNodeCard: { flexDirection: 'row', backgroundColor: COLORS.sidebarSurface, borderRadius: 12, borderWidth: 1, borderColor: COLORS.sidebarBorder, overflow: 'hidden' },
  heroNodeStripe: { width: 5 },
  heroNodeTop: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  heroNodeName: { color: '#FFFFFF', fontSize: 14, fontWeight: '700' },
  cityPill: { backgroundColor: '#1E293B', paddingHorizontal: 7, paddingVertical: 2, borderRadius: 6 },
  cityPillText: { color: '#94A3B8', fontSize: 9, fontWeight: '800' },
  heroNodeMeta: { color: '#94A3B8', fontSize: 11.5, marginTop: 3 },
  engineBadge: { flexDirection: 'row', alignItems: 'center', backgroundColor: '#13223D', alignSelf: 'flex-start', paddingHorizontal: 12, paddingVertical: 8, borderRadius: 999, marginTop: 26 },
  engineDot: { width: 8, height: 8, borderRadius: 4, marginRight: 8 },
  engineText: { color: '#BAE6FD', fontSize: 10.5, fontWeight: '700' },

  formOuter: { flex: 1, justifyContent: 'center', alignItems: 'center', padding: 24 },
  formCard: { width: '100%', maxWidth: 480, backgroundColor: '#FFFFFF', borderRadius: 20, padding: 30, borderWidth: 1, borderColor: COLORS.border },
  formHeaderRow: { flexDirection: 'row', alignItems: 'flex-start', marginBottom: 18 },
  formTitle: { fontSize: 25, fontWeight: '800', color: COLORS.text, letterSpacing: -0.4 },
  formSub: { fontSize: 13, color: COLORS.textSecondary, marginTop: 3 },
  settingsBtn: { width: 38, height: 38, borderRadius: 10, backgroundColor: '#F1F5F9', alignItems: 'center', justifyContent: 'center' },
  settingsBox: { backgroundColor: '#F8FAFC', borderRadius: 12, padding: 12, borderWidth: 1, borderColor: COLORS.border, marginBottom: 14 },
  settingsHint: { fontSize: 11, color: COLORS.textMuted, lineHeight: 16 },
  terminalLabel: { fontSize: 10.5, fontWeight: '800', color: COLORS.textMuted, letterSpacing: 0.6, marginBottom: 7 },
  terminalGrid: { flexDirection: 'row', gap: 8, marginBottom: 16 },
  terminalChip: { flex: 1, paddingVertical: 9, paddingHorizontal: 8, borderRadius: 11, borderWidth: 1.5, borderColor: COLORS.border, backgroundColor: '#F8FAFC', alignItems: 'center' },
  terminalCode: { fontSize: 11, fontWeight: '800' },
  terminalName: { fontSize: 11.5, fontWeight: '700', color: COLORS.textSecondary, marginTop: 2 },
  pwWrap: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  eyeBtn: { width: 42, height: 42, borderRadius: 10, backgroundColor: '#F1F5F9', alignItems: 'center', justifyContent: 'center' },
  divider: { height: 1, backgroundColor: COLORS.border, marginVertical: 18 },
  quickTitle: { fontSize: 10, fontWeight: '800', color: COLORS.textMuted, letterSpacing: 0.6, marginBottom: 10 },
  quickRow: { flexDirection: 'row', gap: 8 },
  quickCard: { flex: 1, paddingVertical: 10, paddingHorizontal: 6, borderRadius: 11, borderWidth: 1.5, backgroundColor: '#F8FAFC', alignItems: 'center' },
  quickCode: { fontSize: 11, fontWeight: '800' },
  quickName: { fontSize: 11, fontWeight: '700', color: COLORS.text, marginTop: 2 },
});
