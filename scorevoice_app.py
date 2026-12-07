import csv, io, sys, subprocess, tempfile, zipfile
from pathlib import Path
import numpy as np
import soundfile as sf
import streamlit as st
from scipy.signal import fftconvolve, butter, sosfilt
from vocal_synth import SAMPLE_RATE
from source_filter_ornaments import generate_phrase
from continuous_voice_profiles import VOICE_PROFILES
from breath_planner import plan_breaths, BREATH_PROFILES
from breath_synth import prepare_breath_phrases
from sampled_breaths import insert_sampled_breaths

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
st.set_page_config(page_title='ScoreVoice', page_icon='🎵', layout='wide')
st.title('ScoreVoice')
st.caption('Score-driven vocal synthesis · Research prototype 1.0')

def run_stage(script, *args):
    result = subprocess.run([sys.executable, str(SRC / script), *map(str,args)], cwd=SRC, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(script + '\n' + result.stdout + '\n' + result.stderr)
    return result.stdout

def prepare(score, suffix, tempo, language):
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        source = folder / ('score' + suffix)
        source.write_bytes(score)
        raw, merged, prepared = [folder / name for name in ('raw.csv','merged.csv','prepared.csv')]
        args = ['--score',source,'--output',raw]
        if tempo is not None:
            path = folder / 'tempo.als'; path.write_bytes(tempo)
            args += ['--tempo-mode','custom','--tempo-file',path]
        logs = [
            run_stage('score_reader.py', *args),
            run_stage(
                'merge_ties.py',
                '--input', raw,
                '--output', merged
            ),
            run_stage(
                'prepare_events.py',
                '--input', merged,
                '--output', prepared,
                '--language', language
            )
        ]
        with prepared.open(encoding='utf-8') as f:
            events = [e for e in csv.DictReader(f) if float(e['duration_seconds']) > 0]
        if not events: raise ValueError('No playable notes found.')
        return events, '\n'.join(logs)

def wav_bytes(audio, subtype='PCM_24'):
    buffer = io.BytesIO(); sf.write(buffer,audio,SAMPLE_RATE,format='WAV',subtype=subtype); return buffer.getvalue()

def render(events, configs, limit, progress):
    events = [e for e in events if float(e['start_seconds']) < limit]
    if not events: raise ValueError('No notes in selected preview.')
    length = round(max(float(e['start_seconds'])+float(e['duration_seconds']) for e in events)*SAMPLE_RATE)+1
    stems = {}
    for i,(part, config) in enumerate(configs.items()):
        notes = sorted([e.copy() for e in events if e['part']==part],key=lambda e:float(e['start_seconds']))
        if not notes: continue
        for a,b in zip(notes,notes[1:]):
            if float(a['start_seconds'])+float(a['duration_seconds']) > float(b['start_seconds'])+.002:
                raise ValueError(f'{part}: overlapping notes. Split polyphonic parts into monophonic voices.')
        profile, breathing, audible = config
        positions = {} if breathing=='None' else plan_breaths(notes,settings=BREATH_PROFILES[breathing])
        phrases = prepare_breath_phrases(notes,positions)
        audio = np.zeros(length,dtype=np.float32)
        for j,phrase in enumerate(phrases):
            progress.progress((i+j/max(1,len(phrases)))/len(configs),text=f'{part} · phrase {j+1}/{len(phrases)}')
            wave = generate_phrase(phrase,use_lyrics=True,use_consonants=True,**VOICE_PROFILES[profile])
            if not np.all(np.isfinite(wave)): raise ValueError(f'Invalid audio in {part}')
            start = round(float(phrase[0]['start_seconds'])*SAMPLE_RATE)
            end = min(length,start+len(wave)); audio[start:end] += wave[:end-start]
        if audible:
            audio = insert_sampled_breaths(
                audio,
                phrases,
                volume=0.0125,
                minimum_rest=0.24,
                maximum_duration=0.38
            )
        stems[part]=audio

        print(f"Rendered {part}: {len(audio)} samples")
        
    progress.progress(1.0,text='Rendering complete')
    
    return stems

def mix(stems, settings, wet, decay, predelay, master):
    n = len(next(iter(stems.values())))
    dry = np.zeros((n,2),dtype=np.float32)
    solo = any(s[3] for s in settings.values())
    for part,audio in stems.items():
        db,pan,mute,isolated = settings[part]
        if mute or (solo and not isolated): continue
        angle = (pan+1)*np.pi/4
        gain = 10**(db/20)
        dry[:,0] += audio*gain*np.cos(angle); dry[:,1] += audio*gain*np.sin(angle)
    if wet>0:
        t = np.arange(max(1,int(decay*SAMPLE_RATE)))/SAMPLE_RATE
        delay = round(predelay*SAMPLE_RATE)
        out = np.zeros((n+len(t)+delay-1,2),dtype=np.float32); out[:n] = dry
        mono = dry.mean(axis=1)
        for ch in range(2):
            ir = np.random.default_rng(42+ch).normal(size=len(t))*np.exp(-6.908*t/decay)
            ir = sosfilt(butter(2,[180,5500],fs=SAMPLE_RATE,btype='bandpass',output='sos'),ir)
            ir /= max(np.linalg.norm(ir),1e-9)
            out[delay:,ch] += wet*fftconvolve(mono,ir).astype(np.float32)
    else: out = dry
    out *= master
    peak = np.max(np.abs(out)); ceiling = 10**(-.3/20)
    if peak>ceiling: out *= ceiling/peak
    return out

with st.sidebar:
    st.header('01 · Score')
    upload = st.file_uploader('MusicXML score',type=['mxl','xml','musicxml'])
    demo = st.checkbox('Use Clair de Lune demo',value=upload is None)
    language = st.selectbox(
        'Lyric language',
        ['English', 'French', 'Custom (Clair de Lune)'],
        index=2 if demo else 0
    )

    language_code = {
        'English': 'english',
        'French': 'french',
        'Custom (Clair de Lune)': 'custom'
    }[language]    
    mode = st.radio('Tempo',['Automatic','Custom Ableton'])
    tempo = st.file_uploader('Ableton project',type=['als']) if mode=='Custom Ableton' else None
    if st.button('Analyse score',type='primary'):
        try:
            if mode=='Custom Ableton' and tempo is None: raise ValueError('Upload an Ableton project first.')
            if demo:
                path=ROOT/'data'/'Clair de lune 01.12.2026.mxl'; data=path.read_bytes(); suffix=path.suffix
            elif upload is not None: data=upload.getvalue(); suffix=Path(upload.name).suffix.lower()
            else: raise ValueError('Upload a score first.')
            with st.spinner('Interpreting score and lyrics…'):
                    events, logs = prepare(
                        data,
                        suffix,
                        tempo.getvalue() if tempo else None,
                        language_code
                    )
            st.session_state['events']=events; st.session_state['logs']=logs
            st.session_state['revision']=st.session_state.get('revision',0)+1
            for key in ('stems','mix'): st.session_state.pop(key,None)
        except Exception as exc: st.error(str(exc))
if 'events' not in st.session_state:
    st.info('Choose a score and click Analyse score to begin.'); st.stop()
events=st.session_state['events']; rev=st.session_state['revision']
parts=list(dict.fromkeys(e['part'] for e in events))
duration=max(float(e['start_seconds'])+float(e['duration_seconds']) for e in events)
a,b,c=st.columns(3); a.metric('Vocal parts',len(parts)); b.metric('Singing events',len(events)); c.metric('Score duration',f'{duration:.1f} s')
with st.expander('Score interpretation log'): st.code(st.session_state['logs'])
st.header('02 · Performance')
mode=st.radio('Render range',['Preview (30 seconds)','Full score'],horizontal=True)
configs={}; names=list(VOICE_PROFILES)
for i,part in enumerate(parts):
    a,b,c,d=st.columns([2,2,2,1]); a.write(part)
    default=part if part in names else 'Solo'
    profile=b.selectbox('Voice profile',names,index=names.index(default),key=f'p{rev}_{i}')
    styles=['None',*BREATH_PROFILES]; style=c.selectbox('Breathing',styles,index=styles.index('intimate' if part=='Solo' else 'choral'),key=f'b{rev}_{i}')
    audible=d.checkbox('Inhalations',value=part=='Solo',key=f'a{rev}_{i}')
    configs[part]=(profile,style,audible and style!='None')
st.caption('Profiles are handcrafted. Sampled inhalations use the original reference singer; leave them off for incompatible voices.')
if st.button('Render voices',type='primary'):
    try:
        st.session_state['stems']=render(events,configs,30 if mode.startswith('Preview') else float('inf'),st.progress(0))
        st.session_state.pop('mix',None)
    except Exception as exc: st.exception(exc)
if 'stems' not in st.session_state: st.stop()
stems=st.session_state['stems']
if not stems:
    st.error("No vocal stems were rendered. Please analyse the score again.")
    st.stop()
st.header('03 · Mixer')
settings={}
for i,part in enumerate(stems):
    a,b,c,d,e=st.columns([2,3,3,1,1]); a.write(part)
    db=b.slider('Volume (dB)',-36.0,6.0,0.0 if part=='Solo' else -4.0,.5,key=f'v{rev}_{i}')
    pan=c.slider('Pan',-1.,1.,0.,.05,key=f'pan{rev}_{i}')
    mute=d.checkbox('Mute',key=f'm{rev}_{i}'); solo=e.checkbox('Solo',key=f's{rev}_{i}')
    settings[part]=(db,pan,mute,solo)
a,b,c,d=st.columns(4)
wet=a.slider('Reverb',0.,.6,.18,.01); decay=b.slider('Decay (s)',.3,5.,2.4,.1); pre=c.slider('Pre-delay (ms)',0,100,25); master=d.slider('Master gain',0.,1.5,.8,.05)
if st.button('Render stereo mix',type='primary'):
    with st.spinner('Mixing…'):
        stereo=mix(stems,settings,wet,decay,pre/1000,master)
        st.session_state['mix']=wav_bytes(stereo)
if 'mix' in st.session_state:
    st.audio(st.session_state['mix'],format='audio/wav'); st.download_button('Download stereo WAV',st.session_state['mix'],'scorevoice_mix.wav','audio/wav')
    st.caption('Mix reflects the last Render stereo mix action. Sample-peak ceiling: −0.30 dBFS; not a true-peak limiter.')
with st.expander('Individual stems'):
    part=st.selectbox('Listen to voice',list(stems)); data=wav_bytes(stems[part],subtype='FLOAT'); st.audio(data,format='audio/wav'); st.download_button('Download selected stem',data,'voice.wav','audio/wav')
    if st.button('Prepare all stems ZIP'):
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,'w',compression=zipfile.ZIP_STORED) as archive:
            for i,(name,audio) in enumerate(stems.items()): archive.writestr(f'{i+1:02d}_voice.wav',wav_bytes(audio,'FLOAT'))
            archive.writestr('parts.txt','\n'.join(f'{i+1:02d}_voice.wav: {name}' for i,name in enumerate(stems)))
        st.download_button('Download all stems',buffer.getvalue(),'scorevoice_stems.zip','application/zip')
st.caption('Research prototype · English/French dictionary-based pronunciation · Partial ornament support · Offline rendering')
