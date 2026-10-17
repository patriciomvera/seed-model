"""Local chromatic key extension; real ROM, update, recovery and arbitration reused."""
from dataclasses import dataclass,replace,asdict
import math
import numpy as np
from v0_4.reference import associative_memory as memory
from v0_4.reference.memory_controller import ControllerDecision,CandidateScore
from v0_4.reference.instinct import decide,read_local_field,eye_bearings,_directed_action,InstinctState,MODE_APPROACH

REPRESENTATION='candidate_local_chroma_v1'


class ChromaConfig:
    """Validated historical numerical fields with a distinct representation identity."""
    def __init__(self,**fields):
        if fields.get('representation')!=REPRESENTATION: raise ValueError('new chromatic representation required')
        base=memory.AssociativeMemoryConfig(**{**fields,'representation':memory.CANDIDATE_LOCAL_V1})
        self.__dict__.update(asdict(base));self.representation=REPRESENTATION


def validate(state,config):
    memory.validate_state_representation(state,config)
    if any(len(x.key)!=7 or x.key[-1] not in (-1,0,1) for x in (*state.entries,*state.trace)):
        raise ValueError('invalid chromatic key state')


def merged_contrasts(contrasts):
    if len(contrasts)!=2 or len(contrasts[0])!=len(contrasts[1]):raise ValueError('ordered binocular contrasts required')
    left,right=(np.asarray(x,dtype=float) for x in contrasts)
    if not np.isfinite(left).all() or not np.isfinite(right).all() or max(abs(left).max(),abs(right).max())>1:
        raise ValueError('contrasts must be finite and within [-1,1]')
    off=math.radians(30);bearings=np.concatenate([eye_bearings(len(left),off),eye_bearings(len(right),-off)])
    return np.concatenate([left,right])[np.argsort(bearings,kind='stable')]


def chroma_summary(ordered,segment):
    value=float(np.median(ordered[segment.start_index:segment.end_index+1]))
    return value,(-1 if value < -1/3 else 1 if value > 1/3 else 0)


@dataclass(frozen=True)
class Decision(ControllerDecision):
    chroma_candidates: tuple=()
    neutral_index: int|None=None
    chosen_index: int|None=None
    ranking_changed: bool=False


@dataclass(frozen=True)
class ChromaController:
    memory_config: object
    enabled: bool=True

    def new_memory_state(self):return memory.new_memory_state(self.memory_config)

    def decide(self,*,ray_profiles,contrasts,energy,instinct_state,rng,memory_state=None):
        state=self.new_memory_state() if memory_state is None else memory_state;validate(state,self.memory_config)
        rom=decide(rng=rng,energy=energy,ray_profiles=ray_profiles,state=instinct_state)
        if rom.mode!=MODE_APPROACH:return Decision(rom,rom,None,'rom',(),0,state)
        candidates=tuple(s for s in read_local_field(ray_profiles)[2] if s.is_compact)
        if not candidates:return Decision(rom,rom,None,'rom',(),0,state)
        ordered=merged_contrasts(contrasts);scored=[];diagnostics=[]
        for seg in candidates:
            action=_directed_action(seg.center_bearing_rad);median,bin_=chroma_summary(ordered,seg)
            key=memory.association_key(ray_profiles,energy,seg,action,self.memory_config)+(bin_,)
            entry=next((e for e in state.entries if e.key==key),None)
            hit=self.enabled and entry is not None and state.completed_transitions-entry.last_update_transition<=self.memory_config.retention_max_age
            value=0.0
            if self.enabled:value,state=memory.score(state,key,self.memory_config)
            scored.append((seg,action,key,value))
            diagnostics.append({'segment_start':seg.start_index,'segment_end':seg.end_index,'median_contrast':median,
                'chroma_bin':bin_,'key':key,'score':value,'retrieval':hit,'action':action,
                'entry_age':state.completed_transitions-entry.last_update_transition if entry else None})
        selected_index=min(range(len(scored)),key=lambda j:(-scored[j][3],scored[j][0].min_distance,j))
        neutral_index=min(range(len(scored)),key=lambda j:(scored[j][0].min_distance,j))
        seg,action,key,_=scored[selected_index];nearest=candidates[neutral_index]
        rom_key=memory.association_key(ray_profiles,energy,nearest,rom.action,self.memory_config)+(chroma_summary(ordered,nearest)[1],)
        if key==rom_key and action==rom.action:final=rom;source='rom_tie' if self.enabled else 'rom_neutral'
        else:
            final=replace(rom,turn_rad=float(action[0]),forward=float(action[1]),policy_source='seed_model.associative_approach_selector_v0_3',
                cue_offset_rad=float(seg.center_bearing_rad),cue_distance=float(seg.min_distance),cue_width_rad=float(seg.width_rad),
                state=InstinctState(mode=MODE_APPROACH,cue_offset_rad=float(seg.center_bearing_rad-action[0]),lost_age=0))
            source='memory' if self.enabled else 'rom_neutral'
        return Decision(rom,final,key,source,tuple(CandidateScore(s[2],float(s[3])) for s in scored),
            sum(d['retrieval'] for d in diagnostics),state,tuple(diagnostics),neutral_index,selected_index,selected_index!=neutral_index)

    def complete(self,state,*,selected_key,mode,energy_before,energy_after):
        validate(state,self.memory_config)
        if not self.enabled:return state,None
        return memory.update_after_transition(state,issued_approach_key=selected_key if mode==MODE_APPROACH else None,
            energy_before=energy_before,energy_after=energy_after,config=self.memory_config)


@dataclass(frozen=True)
class LocalView:
    """Only local numeric contrasts accompany the real choose_action interface."""
    controller: ChromaController
    contrasts: tuple

    def decide(self,**inputs):return self.controller.decide(contrasts=self.contrasts,**inputs)


def credit_record(before,after,proposal,enabled,config,reward):
    """Passive expansion of the unchanged update; never a second update call."""
    old={x.key:x for x in before.entries};new={x.key:x for x in after.entries}
    trace=[(x.key,x.age+1) for x in proposal.associative.memory_state.trace if x.age+1<config.trace_horizon]
    if proposal.decision.mode=='approach':trace.append((proposal.associative.selected_key,0))
    weights={}
    if enabled:
        for key,age in trace:weights[key]=weights.get(key,0)+config.trace_decay**age
    total=sum(weights.values());transition=before.completed_transitions+1
    expired=[key for key,e in old.items() if transition-e.last_update_transition>config.retention_max_age] if enabled else []
    shadow={key:e for key,e in old.items() if key not in expired};credits=[];evicted=[]
    for key in sorted(weights):
        entry=shadow.get(key)
        if entry is None and len(shadow)>=config.capacity:
            victim=min(shadow.values(),key=lambda x:(x.last_update_transition,x.key));evicted.append(victim.key);del shadow[victim.key]
        value=entry.value if entry else 0.0;fraction=weights[key]/total
        updated=value+config.learning_rate*fraction*(reward-value)
        shadow[key]=memory.AssociationEntry(key,updated,transition)
        credits.append({'key':key,'chroma_bin':key[-1],'weight':fraction,'value_before':value,'value_after':updated,
                        'retained_after':key in new})
    if enabled and tuple(sorted(shadow.values(),key=lambda x:x.key))!=after.entries:
        raise RuntimeError('passive credit accounting disagrees with actual update')
    return {'enabled':enabled,'reward':reward,'credits':credits,'expired':expired,'evicted':evicted}
