import React, {useEffect, useState} from "react";

function App(){
  const [emails, setEmails] = useState([]);
  const [selected, setSelected] = useState(null);

  useEffect(()=>{ fetchEmails() },[]);

  async function fetchEmails(){
    const res = await fetch("http://localhost:8000/emails");
    const data = await res.json();
    setEmails(data);
  }

  async function sendEmail(id){
    await fetch(`http://localhost:8000/send/${id}`, {method: "POST"});
    fetchEmails();
  }

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <h1 className="text-2xl font-bold mb-4">Support Inbox</h1>
      <div className="flex gap-6">
        <div className="w-1/3">
          {emails.map(e => (
            <div key={e.id} className="border p-3 rounded mb-2 cursor-pointer" onClick={()=>setSelected(e)}>
              <div className="font-semibold">{e.subject}</div>
              <div className="text-xs text-gray-500">{e.sender}</div>
              <div className="text-sm mt-1">{e.priority} • {e.sentiment}</div>
            </div>
          ))}
        </div>
        <div className="flex-1 border p-4 rounded">
          {selected ? (
            <>
              <h2 className="text-xl font-semibold">{selected.subject}</h2>
              <div className="text-sm text-gray-500">{selected.sender} • {selected.received_at}</div>
              <pre className="whitespace-pre-wrap my-4">{selected.body}</pre>
              <h3 className="font-semibold">AI Draft</h3>
              <textarea className="w-full h-40 border p-2" defaultValue={selected.draft_response} id="draft"></textarea>
              <div className="mt-2">
                <button className="px-3 py-1 bg-blue-600 text-white rounded" onClick={async ()=>{
                  const newText = document.getElementById('draft').value;
                  // call API to update draft (not implemented above); for now just send stored draft
                  await fetch(`http://localhost:8000/send/${selected.id}`, {method:"POST"});
                  fetchEmails();
                }}>Send Reply</button>
              </div>
            </>
          ) : <div>Select an email</div>}
        </div>
      </div>
    </div>
  )
}

export default App;
