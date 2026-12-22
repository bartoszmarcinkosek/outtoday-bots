import React from 'react';
import { I18nManager, View } from 'react-native';
import { registerRootComponent } from 'expo';

import App from './App';
import { ErrorBoundary } from './src/ErrorBoundary';
import { installErrorReporting } from './src/errors';

installErrorReporting();

// 22.12.2026 (opinia z Google Play, telefon po arabsku: „it says OutToday backwards”): apka jest po angielsku, więc układ
// zawsze od lewej do prawej. allowRTL działa od następnego uruchomienia (także okna Modal), direction na głównym widoku – od razu.
try { I18nManager.allowRTL(false); I18nManager.swapLeftAndRightInRTL(false); } catch {}

// registerRootComponent calls AppRegistry.registerComponent('main', () => App);
function Root() {
  return React.createElement(ErrorBoundary, null, React.createElement(View, { style: { flex: 1, direction: 'ltr' } }, React.createElement(App)));
}
registerRootComponent(Root);
