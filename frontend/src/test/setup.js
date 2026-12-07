import '@testing-library/jest-dom/vitest';
import { cleanup } from '@testing-library/react';
import { afterEach, vi } from 'vitest';

afterEach(() => {
  cleanup();
  // Sem isto, um mock de API definido num teste vaza para o próximo e o
  // resultado passa a depender da ordem em que os testes rodam.
  vi.clearAllMocks();
  localStorage.clear();
});
