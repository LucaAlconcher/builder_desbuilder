import React, { useState } from 'react';
import CleanerRoute from './components/CleanerRoute';
import MergeRoute from './components/MergeRoute';

function App() {
  const [view, setView] = useState('cleaner'); // 'cleaner' o 'merger'

  return (
    <div>
      {/* Selector de Herramienta */}
      <div className="fixed top-4 right-4 z-50 flex gap-2 bg-black/50 p-1 rounded-full border border-white/10 backdrop-blur-md">
        <button 
          onClick={() => setView('cleaner')}
          className={`px-4 py-2 rounded-full text-xs font-bold transition-all ${view === 'cleaner' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'}`}
        >
          Limpiador
        </button>
        <button 
          onClick={() => setView('merger')}
          className={`px-4 py-2 rounded-full text-xs font-bold transition-all ${view === 'merger' ? 'bg-purple-600 text-white' : 'text-slate-400 hover:text-white'}`}
        >
          Unificador
        </button>
      </div>

      {/* Renderizado Condicional */}
      {view === 'cleaner' ? <CleanerRoute /> : <MergeRoute />}
    </div>
  );
}

export default App;