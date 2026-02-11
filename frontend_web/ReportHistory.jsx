import React from 'react';
import './App.css';

function ReportHistory({ history, onBack }) {
  const downloadExcel = (report) => {
    const tableContent = `
      <html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel" xmlns="http://www.w3.org/TR/REC-html40">
      <head>
        <meta charset="utf-8" />
        <!--[if gte mso 9]><xml><x:ExcelWorkbook><x:ExcelWorksheets><x:ExcelWorksheet><x:Name>Reporte Ukura</x:Name><x:WorksheetOptions><x:DisplayGridlines/></x:WorksheetOptions></x:ExcelWorksheet></x:ExcelWorksheets></x:ExcelWorkbook></xml><![endif]-->
      </head>
      <body>
        <h2>Reporte de Evaluación - ${report.testTitle}</h2>
        <p>Fecha: ${new Date(report.date).toLocaleString()}</p>
        <p>Puntaje: ${report.score} / ${report.totalQuestions} (${Math.round((report.score / report.totalQuestions) * 100)}%)</p>
        <br/>
        <table>
          <thead>
            <tr>
              <th style="background-color: #f8f9fa; border: 1px solid #ddd; padding: 10px;">Letra</th>
              <th style="background-color: #f8f9fa; border: 1px solid #ddd; padding: 10px;">Resultado</th>
              <th style="background-color: #f8f9fa; border: 1px solid #ddd; padding: 10px;">Tiempo (s)</th>
            </tr>
          </thead>
          <tbody>
            ${report.details.map(row => `
              <tr>
                <td style="border: 1px solid #ddd; padding: 10px;">${row.question}</td>
                <td style="border: 1px solid #ddd; padding: 10px; color: ${row.status === 'correct' ? '#27ae60' : '#c0392b'};">
                  ${row.status === 'correct' ? 'Correcto' : 'Fallido'}
                </td>
                <td style="border: 1px solid #ddd; padding: 10px;">${row.time}</td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </body>
      </html>
    `;

    const blob = new Blob([tableContent], { type: 'application/vnd.ms-excel' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    const filename = `reporte_${report.testTitle.replace(/\s+/g, '_')}_${new Date(report.date).toISOString().slice(0,10)}.xls`;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="app-container">
      <header className="app-header practice-mode-header">
        <button className="nav-btn back-btn" onClick={onBack}>← Volver</button>
        <div className="header-titles">
          <h1>Historial de Reportes</h1>
          <p>Consulta tus evaluaciones pasadas</p>
        </div>
        <div style={{width: '60px'}}></div>
      </header>

      <div className="dashboard-content" style={{ padding: '20px', maxWidth: '800px', margin: '0 auto' }}>
        {history.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px', color: '#666' }}>
            <h2>🚫 No hay reportes guardados aún</h2>
            <p>Completa una evaluación para verla aquí.</p>
          </div>
        ) : (
          <div className="reports-list" style={{ display: 'grid', gap: '15px' }}>
            {[...history].reverse().map((report, index) => (
              <div key={index} style={{ 
                background: 'white', 
                padding: '20px', 
                borderRadius: '10px', 
                boxShadow: '0 4px 6px rgba(0,0,0,0.05)',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                borderLeft: `5px solid ${report.passed ? '#2ecc71' : '#e74c3c'}`
              }}>
                <div>
                  <h3 style={{ margin: '0 0 5px 0', color: '#2c3e50' }}>{report.testTitle}</h3>
                  <div style={{ fontSize: '0.9rem', color: '#7f8c8d' }}>
                    📅 {new Date(report.date).toLocaleString()}
                  </div>
                  <div style={{ marginTop: '5px', fontWeight: 'bold', color: report.passed ? '#27ae60' : '#c0392b' }}>
                    Nota: {report.score}/{report.totalQuestions} ({Math.round((report.score / report.totalQuestions) * 100)}%) 
                    {report.passed ? ' - APROBADO' : ' - REPROBADO'}
                  </div>
                </div>
                
                <button 
                  onClick={() => downloadExcel(report)}
                  style={{
                    padding: '8px 16px',
                    backgroundColor: '#2980b9',
                    color: 'white',
                    border: 'none',
                    borderRadius: '5px',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '5px'
                  }}
                >
                  📥 Descargar
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default ReportHistory;
