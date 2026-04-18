import React, { useState, useEffect, useRef } from 'react';
import { Layers, Merge, Database, X, Loader2, Terminal as TerminalIcon, CheckCircle2, AlertCircle, Info, Edit3 } from 'lucide-react';

const MergeRoute = () => {
  const [activos, setActivos] = useState(['PET-16', 'PET-818']);
  const [inputValue, setInputValue] = useState('');
  const [customName, setCustomName] = useState('Falla Com'); // Estado para el nombre personalizado
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState([]);
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [status]);

  const addActivo = (e) => {
    if (e.key === 'Enter' && inputValue.trim()) {
      const nuevo = inputValue.trim().toUpperCase();
      if (!activos.includes(nuevo)) {
        setActivos([...activos, nuevo]);
      }
      setInputValue('');
    }
  };

  const removeActivo = (tag) => {
    setActivos(activos.filter(a => a !== tag));
  };

  const startMerging = async () => {
    setLoading(true);
    setStatus([{ msg: ">>> Iniciando proceso de unificación por Dock ID...", type: "info" }]);

    try {
      const response = await fetch('http://localhost:5000/generate-mission', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          activos,
          nombre_base: customName // Aquí enviamos el nombre que escribiste
        })
      });

      if (!response.ok) throw new Error("Error en el servidor");
      const data = await response.json();

      setStatus(prev => [...prev,
      { msg: `>>> Nombre base aplicado: ${customName}`, type: "info" },
      { msg: `>>> Agrupando activos por Dock...`, type: "info" },
      { msg: `✅ Éxito: Se unificaron misiones en ${data.total_docks} Docks.`, type: "success" },
      { msg: `📂 Archivos guardados como: ${customName}-...`, type: "info" }
      ]);
    } catch (error) {
      setStatus(prev => [...prev, { msg: `❌ ERROR: El servidor no responde.`, type: "error" }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0b0e14] text-slate-200 p-4 md:p-8 font-sans selection:bg-purple-500/30">
      <div className="max-w-5xl mx-auto">

        <header className="flex items-center gap-5 mb-12">
          <div className="p-4 bg-gradient-to-br from-purple-600 to-indigo-700 rounded-2xl shadow-xl">
            <Layers size={32} className="text-white" />
          </div>
          <div>
            <h1 className="text-4xl font-black text-white italic underline decoration-purple-500/50">MergeRoute</h1>
            <p className="text-slate-400 italic">DJI Mission Intelligent Merger Route</p>
          </div>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">

          <div className="lg:col-span-4 space-y-6">
            <div className="bg-slate-800/40 backdrop-blur-md p-6 rounded-3xl border border-purple-500/20">

              {/* INPUT PARA EL NOMBRE PERSONALIZADO */}
              <div className="mb-6 space-y-2">
                <label className="text-[10px] font-bold text-purple-400 uppercase tracking-widest flex items-center gap-2">
                  <Edit3 size={12} /> Nombre del Archivo
                </label>
                <input
                  type="text"
                  placeholder="Ej: Falla Com"
                  className="w-full bg-black/40 border border-slate-700 rounded-xl py-2 px-4 focus:ring-2 focus:ring-purple-500 outline-none transition-all"
                  value={customName}
                  onChange={(e) => setCustomName(e.target.value)}
                />
              </div>

              <h2 className="flex items-center gap-2 font-bold mb-4 text-slate-400 uppercase text-xs tracking-widest">
                <Database size={18} /> Activos
              </h2>

              <div className="flex flex-wrap gap-2 mb-6 min-h-[80px]">
                {activos.map(a => (
                  <span key={a} className="flex items-center gap-2 bg-purple-500/10 text-purple-300 px-3 py-1.5 rounded-xl text-sm border border-purple-500/20">
                    {a}
                    <X size={14} className="cursor-pointer" onClick={() => removeActivo(a)} />
                  </span>
                ))}
              </div>

              <input
                type="text"
                placeholder="Añadir activo..."
                className="w-full bg-black/40 border border-slate-700 rounded-xl py-3 px-4 outline-none focus:border-purple-500 transition-all mb-4"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyDown={addActivo}
              />

              <button
                onClick={startMerging}
                disabled={loading || activos.length < 2}
                className={`w-full py-4 rounded-2xl font-black text-sm uppercase flex items-center justify-center gap-3 transition-all ${loading ? 'bg-slate-700' : 'bg-gradient-to-r from-purple-600 to-indigo-600 text-white'
                  }`}
              >
                {loading ? <Loader2 className="animate-spin" /> : <Merge />}
                {loading ? 'Unificando...' : 'Unificar Misiones'}
              </button>
            </div>
          </div>

          <div className="lg:col-span-8">
            <div className="bg-[#020617] rounded-3xl border border-slate-800 h-[550px] flex flex-col overflow-hidden">
              <div className="px-6 py-4 bg-slate-900/50 border-b border-slate-800 text-purple-400 flex items-center gap-2">
                <TerminalIcon size={18} />
                <span className="text-xs font-bold uppercase">Merge Console</span>
              </div>
              <div ref={scrollRef} className="p-6 overflow-y-auto flex-1 font-mono text-sm space-y-3">
                {status.map((s, i) => (
                  <div key={i} className={`flex gap-3 ${s.type === 'success' ? 'text-green-400' : s.type === 'error' ? 'text-red-400' : 'text-slate-400'}`}>
                    <span className="text-slate-600">[{new Date().toLocaleTimeString()}]</span>
                    <span>{s.msg}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

        </div>
      </div>
    </div>
  );
};

export default MergeRoute;