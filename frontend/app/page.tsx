import {readFileSync} from 'node:fs'
export default function Page(){
 const html=readFileSync('../reports/KarnQuantAI.html','utf8')
 return <iframe sandbox="allow-scripts" title="KarnQuant AI research console" srcDoc={html} style={{height:'100dvh',width:'100%',border:0,display:'block'}}/>
}
