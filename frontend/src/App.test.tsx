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

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => ({
      json: async () => String(input).includes('/summary') ? summary : alerts,
    }) as Response);

    host = document.createElement('div');
    document.body.append(host);
    root = createRoot(host);
    await act(async () => {
      root?.render(<App />);
    });

    expect(host.textContent).toContain('138');
    expect(host.textContent).toContain('25 roads monitored');
    expect(host.textContent).toContain('NL-001');
    expect(host.textContent).toContain('Congestion is elevated.');
  });
});