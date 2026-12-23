// Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
// Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
// Modificado em 2026: refeito em TypeScript e React por Erik Zilli.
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
