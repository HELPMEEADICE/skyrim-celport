"""Host-side recovery policy. Successful builds always go back to vision review."""
class Supervisor:
 def __init__(self):
  self.counts={};self.previous=None;self.pending=None;self.repeat=0;self.memory=[]
 def note(self,kind,description):
  self.memory=(self.memory+[description])[-6:]
  self.counts[kind]=self.counts.get(kind,0)+1
  if self.counts[kind]>=dict(parse=2,package=2,tool=4,build=2).get(kind,3):self.pending=kind
 def result(self,status,diagnosis):
  self.counts.clear()
  if not status:
   self.repeat=0;self.previous=None;self.pending=None
   return
  self.repeat=self.repeat+1 if self.previous==diagnosis else 1
  self.previous=diagnosis
  if self.repeat>=3:self.pending='unchanged'
 def restart(self):
  why=self.pending
  self.pending=None;self.repeat=0;self.counts.clear()
  return why
