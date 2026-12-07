import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import usePageTitle from '../hooks/usePageTitle';

const emptyForm = {
  username: '', email: '', password: '', first_name: '', last_name: '',
  phone: '', cpf: '',
};

// Deixa o CPF legível enquanto a pessoa digita. O backend guarda só os dígitos.
function formatarCpf(valor) {
  const d = valor.replace(/\D/g, '').slice(0, 11);
  if (d.length <= 3) return d;
  if (d.length <= 6) return `${d.slice(0, 3)}.${d.slice(3)}`;
  if (d.length <= 9) return `${d.slice(0, 3)}.${d.slice(3, 6)}.${d.slice(6)}`;
  return `${d.slice(0, 3)}.${d.slice(3, 6)}.${d.slice(6, 9)}-${d.slice(9)}`;
}

export default function Register() {
  usePageTitle('Criar conta');
  const [form, setForm] = useState(emptyForm);
  const [error, setError] = useState('');
  const { register } = useAuth();
  const navigate = useNavigate();

  function handleChange(field, value) {
    setForm((prev) => ({ ...prev, [field]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    try {
      await register(form);
      navigate('/');
    } catch (err) {
      const data = err.response?.data;
      setError(data ? Object.values(data).flat().join(' ') : 'Não foi possível criar sua conta.');
    }
  }

  return (
    <div className="auth-form">
      <h1>Criar conta</h1>
      <form onSubmit={handleSubmit}>
        <input placeholder="Usuário" value={form.username} onChange={(e) => handleChange('username', e.target.value)} required />
        <input placeholder="E-mail" type="email" value={form.email} onChange={(e) => handleChange('email', e.target.value)} required />
        <input placeholder="Nome" value={form.first_name} onChange={(e) => handleChange('first_name', e.target.value)} />
        <input placeholder="Sobrenome" value={form.last_name} onChange={(e) => handleChange('last_name', e.target.value)} />
        <input placeholder="Telefone" value={form.phone} onChange={(e) => handleChange('phone', e.target.value)} />
        <input
          placeholder="CPF (necessário para o pagamento)"
          inputMode="numeric"
          value={form.cpf}
          onChange={(e) => handleChange('cpf', formatarCpf(e.target.value))}
        />
        <input placeholder="Senha" type="password" value={form.password} onChange={(e) => handleChange('password', e.target.value)} required minLength={8} />
        {error && <p className="error-message">{error}</p>}
        <button type="submit">Criar conta</button>
      </form>
    </div>
  );
}
