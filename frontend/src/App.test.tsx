import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, describe, expect, it, vi } from 'vitest';

import App from './App';

Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true });

describe('FlowCast dashboard', () => {
  let root: Root | undefined;
  let host: HTMLDivElement | undefined;

  afterEach(() => {
    if (root) {
      act(() => root?.unmount());
      root = undefined;
    }
    host?.remove();
    host = undefined;
    vi.restoreAllMocks();
  });

  it('renders metrics and alerts returned by the API', async () => {
    const summary = {
      roads: 25,
      samples: 174077,
      average_volume: 430.63,
      average_speed: 42.41,
      latest_volume: 137.64,
      dominant_congestion: 'Free-flow',
      alert_roads: 1,
      corridor_risk: 0,
    };
    const alerts = [{
      id: 'A-NL-001',
      road_id: 'NL-001',
      severity: 'Heavy',
      vc_ratio: 0.9,
      message: 'Congestion is elevated.',
    }];

    const responses: Record<string, unknown> = {
      '/analytics/summary': summary,
      '/alerts': alerts,
      '/recommendations': [],
      '/segments': { segments: [] },
      '/predictions': { road_id: 'NL-001', forecast: { volume: 240, speed: 40 }, confidence: 0.8, horizon_min: 15 },
      '/analytics/trends': { labels: [], volume: [], speed: [] },
      '/analytics/heatmap': { cells: [] },
      '/analytics/compare': { series: [] },
      '/models/performance': { status: 'trained', metrics: {} },
      '/models/evaluation-details': {},
      '/models/feature-importance': {},
      '/analytics/forecasts': { rows: [] },
      '/analytics/weather-impact': { conditions: [] },
      '/reports/data-quality': { report: '# Data quality' },
      '/models/cards': { diffusion_gru: '# Model card' },
    };
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const path = String(input).replace('/api/v1', '');
      const responseKey = Object.keys(responses).find((key) => path.startsWith(key));
      return { ok: true, status: 200, statusText: 'OK', json: async () => (responseKey ? responses[responseKey] : null) } as Response;
    });

    host = document.createElement('div');
    document.body.append(host);
    root = createRoot(host);
    await act(async () => {
      root?.render(<App />);
    });

    expect(host.textContent).toContain('138');
    expect(host.textContent).toContain('measured samples');
    expect(host.textContent).toContain('NL-001');
    expect(host.textContent).toContain('Congestion is elevated.');

    const navigationButtons = host.querySelectorAll('nav button');
    expect(navigationButtons).toHaveLength(11);
    for (const button of navigationButtons) {
      await act(async () => button.dispatchEvent(new MouseEvent('click', { bubbles: true })));
      expect(host.querySelector('section[aria-label]')?.getAttribute('aria-label')).toBe(button.textContent?.replace(/^\d+/, ''));
    }
  });
});