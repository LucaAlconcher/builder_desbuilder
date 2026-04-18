import React, { useState, useEffect, useRef } from 'react';
import { Plane, Trash2, Database, X, Loader2, Terminal as TerminalIcon, CheckCircle2, AlertCircle } from 'lucide-react';

const CleanerRoute = () => {
  const [activos, setActivos] = useState(['PET-16', 'PET-818', 'PET-837']);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState([]);
  const scrollRef = useRef(null);

  // Auto-scroll para la terminal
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

  const startCleaning = async () => {
    setLoading(true);
    setStatus([{ msg: ">>> Iniciando conexión con backend Python...", type: "info" }]);
    
    try {
      // LLAMADA REAL AL BACKEND
      const response = await fetch('http://localhost:5000/generate-mission', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ activos , nombre_base:"" })
      });
      console.log(response);
      
      if (!response.ok) throw new Error("Error en la respuesta del servidor");

      const data = await response.json();
      
      setStatus(prev => [...prev, 
        { msg: `>>> Análisis de DB completado.`, type: "info" },
        { msg: `>>> Procesando ${data.total_rutas || 0} rutas encontradas...`, type: "info" },
        { msg: `✅ ¡Limpieza finalizada! Archivos generados en carpeta /poc`, type: "success" }
      ]);
    } catch (error) {
      setStatus(prev => [...prev, { msg: `❌ ERROR: No se pudo conectar con el script de Python.`, type: "error" }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0f172a] text-slate-200 p-4 md:p-8 font-sans selection:bg-blue-500/30">
      <div className="max-w-5xl mx-auto">
        
        {/* Header */}
        <header className="flex items-center gap-5 mb-12 animate-in fade-in slide-in-from-top duration-700">
          <div className="p-4 bg-gradient-to-br from-blue-600 to-blue-700 rounded-2xl shadow-2xl shadow-blue-900/40 ring-1 ring-blue-400/30">
            <Plane size={32} className="text-white" />
          </div>
          <div>
            <h1 className="text-4xl font-black tracking-tight text-white">CleanerRoute</h1>
            <p className="text-slate-400 font-medium">DJI Mission Intelligent Cleaner Route</p>
          </div>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          
          {/* Panel de Control */}
          <div className="lg:col-span-4 space-y-6">
            <div className="bg-slate-800/50 backdrop-blur-sm p-6 rounded-3xl border border-slate-700/50 shadow-xl">
              <h2 className="flex items-center gap-2 font-bold mb-6 text-blue-400 uppercase text-xs tracking-widest">
                <Database size={18} /> Configuración de Activos
              </h2>
              
              <div className="flex flex-wrap gap-2 mb-6 min-h-[100px] content-start">
                {activos.map(a => (
                  <span key={a} className="flex items-center gap-2 bg-blue-500/10 text-blue-300 px-3 py-1.5 rounded-xl text-sm border border-blue-500/20 group hover:bg-blue-500/20 transition-all">
                    {a} 
                    <X size={14} className="cursor-pointer hover:text-white transition-colors" onClick={() => removeActivo(a)} />
                  </span>
                ))}
              </div>

              <div className="space-y-4">
                <label className="text-xs font-semibold text-slate-500 uppercase px-1">Añadir Activo</label>
                <input 
                  type="text"
                  placeholder="Ej: PET-16 (Enter)"
                  className="w-full bg-slate-900/50 border border-slate-700 rounded-xl py-3 px-4 focus:outline-none focus:ring-2 focus:ring-blue-500/50 focus:border-blue-500 transition-all placeholder:text-slate-600"
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  onKeyDown={addActivo}
                />
              </div>

              <button 
                onClick={startCleaning}
                disabled={loading || activos.length === 0}
                className={`w-full mt-8 py-4 rounded-2xl font-black text-sm uppercase tracking-widest flex items-center justify-center gap-3 transition-all transform active:scale-95 ${
                  loading 
                    ? 'bg-slate-700 text-slate-500 cursor-not-allowed' 
                    : 'bg-white text-slate-900 hover:bg-blue-50 hover:shadow-2xl hover:shadow-white/10'
                }`}
              >
                {loading ? <Loader2 className="animate-spin" size={20} /> : <Trash2 size={20} />}
                {loading ? 'Procesando Rutas' : 'Ejecutar Limpieza'}
              </button>
            </div>
          </div>

          {/* Terminal de Status */}
          <div className="lg:col-span-8">
            <div className="bg-[#020617] rounded-3xl border border-slate-800 shadow-2xl flex flex-col h-[550px] overflow-hidden ring-1 ring-white/5">
              
              {/* Barra superior terminal */}
              <div className="flex items-center justify-between px-6 py-4 bg-slate-900/50 border-b border-slate-800">
                <div className="flex items-center gap-3">
                  <TerminalIcon size={18} className="text-slate-500" />
                  <span className="text-xs font-bold text-slate-400 uppercase tracking-tighter">System Output</span>
                </div>
                <div className="flex gap-2">
                  <div className="w-3 h-3 rounded-full bg-slate-800" />
                  <div className="w-3 h-3 rounded-full bg-slate-800" />
                  <div className="w-3 h-3 rounded-full bg-blue-500/50" />
                </div>
              </div>

              {/* Logs */}
              <div 
                ref={scrollRef}
                className="p-6 overflow-y-auto flex-1 font-mono text-sm space-y-3 scrollbar-thin scrollbar-thumb-slate-800"
              >
                {status.length === 0 && (
                  <div className="flex flex-col items-center justify-center h-full text-slate-700 space-y-4">
                    <CheckCircle2 size={48} strokeWidth={1} />
                    <p className="italic">Sistema listo para procesar KMZ...</p>
                  </div>
                )}
                {status.map((s, i) => (
                  <div key={i} className={`flex gap-3 animate-in fade-in slide-in-from-left duration-300 ${
                    s.type === 'success' ? 'text-green-400' : 
                    s.type === 'error' ? 'text-red-400' : 
                    'text-slate-400'
                  }`}>
                    <span className="text-slate-600 shrink-0">[{new Date().toLocaleTimeString([], {hour12: false})}]</span>
                    <span className={s.type === 'error' ? 'font-bold' : ''}>{s.msg}</span>
                  </div>
                ))}
                {loading && (
                  <div className="flex items-center gap-2 text-blue-400 animate-pulse">
                    <span>{'>'}</span>
                    <span className="w-2 h-4 bg-blue-400 animate-bounce" />
                  </div>
                )}
              </div>
            </div>
          </div>

        </div>
      </div>
    </div>
  );
};

export default CleanerRoute;