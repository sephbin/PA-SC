from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, render, redirect
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from .models import *

def index(request, root="0", path=None):
	log = []
	try:
		import requests
		import markdown
		import re, glob, os, json
		import git


		mediaPath = settings.MEDIA_ROOT
		subpath = os.path.join(mediaPath,"mimir",root)
		# try:	git.Repo.clone_from("https://github.com/sephbin/SyCoDe_Scribe", subpath)
		# try:	git.Repo.clone_from("https://github.com/sephbin/ultimaThule_campaign", subpath)
		# try:	git.Repo.clone_from("https://github.com/sephbin/strangercollective-vault", subpath)
		# try:	git.Repo.clone_from("https://github.com/sephbin/obsidian", subpath, 
		# 	multi_options=['--depth 1','--filter blob:limit=1m']
		# 	)
		# except Exception as e:
		# 	log.append(str(e))
		# 	print(e)
		# 	try:
		# 		repo = git.Repo(subpath)
		# 		o = repo.remotes.origin
		# 		o.pull()
		# 		print(o)
		# 	except Exception as e:
		# 		print(e)
		# 		log.append(str(e))
		# globPath = os.path.join(subpath,"**","*.md")
		# md_files = glob.glob(globPath, recursive = True)
		# log.append(subpath)
		# log.append(md_files)

		r = requests.get("https://sephbin.github.io/obsidian/directory.json")
		r = r.json()
		r = list(map(lambda i: i.replace(".\\","https://sephbin.github.io/obsidian/"), r))
		r = list(map(lambda i: i.replace("\\","/"), r))
		# print(r)
		searchFile = "README.md"
		if path:
			searchFile = path
		# print(searchFile)
		mdtext = ""
		for i in r:
			if i.endswith(searchFile):
				print("bingo")
				mdtext = requests.get(i).text
				print(mdtext)
				
		# return JsonResponse([searchFile]+r,safe=False)
		# md_files = list(filter(lambda x:x.endswith(searchFile), md_files))
		# with open(md_files[0],"r", encoding='utf8') as file:
		# 	mdtext = file.read()
		
		# \[{2}(.+?)\]{2}
		#########################################################
		search = re.finditer(r"\[{2}(.+?)\]{2}", mdtext)
		print(search)
		for s in search:
			try:
				print(s)
		# 		print("--")
				fromString = s.group(1)
				try:	toString = fromString.split("|")[1]
				except:	toString = fromString
				toLink = fromString.split("|")[0]
				fromString = "[[%s]]"%(fromString)
				toString = "[%s]"%(toString)
				toLink = "(%s.md)"%(toLink)
				mdtext = mdtext.replace(fromString,toString+toLink)
		# 		print("----")
			except: pass
		mdtext = mdtext.replace("\n","\n\n")
		mdtext = mdtext.replace("\t","")
		#########################################################

		print(mdtext)
		html = markdown.markdown(mdtext)
		print(html)
		search = re.finditer(r"(<h[0-9].+?</h[0-9]>)", html)
		for index, s in enumerate(search):
			if index == 0:
				html = html.replace(s.group(1), s.group(1)+'<div class="columns">')
			if index != 0:
				html = html.replace(s.group(1), "</div>"+s.group(1)+'<div class="columns">')
		# html = html+"<br>"+json.dumps(log)

		# https://sephbin.github.io/SyCoDe_Scribe/
		# https://raw.githubusercontent.com/sephbin/SyCoDe_Scribe/main/README.md
		# context = {"markdown":html, "title":path.replace(".md","")}
		try:	title = path.replace(".md","")
		except: title = ""
		context = {"markdown":html, "title":title}
		return render(request, "page.html", context)
	except Exception as e:
		return JsonResponse({"log":log, "error":str(e)})