import '@fontsource-variable/source-sans-3';
import '@fortawesome/fontawesome-free/css/all.min.css';
import './estilos/base.css';
import './estilos/casca.css';
import './estilos/componentes.css';
import './estilos/pecas.css';
import './estilos/comunicacao.css';
import './estilos/modelos.css';
import './estilos/administracao.css';
import './estilos/movimento.css';
import './estilos/impressao.css';
import { createRoot } from 'react-dom/client';
import { App } from './App.tsx';
import { comecarTema } from './casca/tema.ts';

comecarTema();
createRoot(document.getElementById('app')!).render(<App />);
